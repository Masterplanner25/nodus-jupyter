"""Live integration test — drives the Nodus kernel via jupyter_client
without needing a browser or JupyterLab UI."""

import queue
import sys
import time

import jupyter_client


def run_cell(kc, code, timeout=15):
    """Execute code and return (stdout, stderr, error)."""
    msg_id = kc.execute(code)
    stdout_parts = []
    stderr_parts = []
    error = None

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            msg = kc.get_iopub_msg(timeout=1.0)
        except queue.Empty:
            continue
        # Skip messages from other requests, such as the busy/idle status of
        # the kernel_info request above, which would otherwise end this cell.
        if msg["parent_header"].get("msg_id") != msg_id:
            continue
        mt = msg["msg_type"]
        content = msg["content"]
        if mt == "stream":
            if content["name"] == "stdout":
                stdout_parts.append(content["text"])
            else:
                stderr_parts.append(content["text"])
        elif mt == "error":
            error = content.get("evalue", "unknown error")
        elif mt == "status" and content.get("execution_state") == "idle":
            break

    stderr = "".join(stderr_parts)
    # Kernel sends errors as stderr stream messages; treat non-empty stderr as error.
    if error is None and stderr:
        error = stderr
    return "".join(stdout_parts), stderr, error


def check(label, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {label}" + (f": {detail}" if detail else ""))
    return condition


def main():
    print("Starting Nodus kernel via jupyter_client...")
    km = jupyter_client.KernelManager(kernel_name="nodus")
    km.start_kernel()
    kc = km.client()
    kc.start_channels()

    # Wait for kernel to be ready
    try:
        kc.wait_for_ready(timeout=15)
    except RuntimeError as e:
        print(f"Kernel failed to start: {e}")
        km.shutdown_kernel()
        sys.exit(1)

    all_pass = True

    # --- Test 0: kernel_info_reply names the running nodus-lang (#4) ---
    print("Test 0: kernel_info_reply language version")
    from nodus.support.version import __version__ as nodus_version

    reply = kc.kernel_info(reply=True, timeout=15)["content"]
    lang_version = reply["language_info"].get("version")
    all_pass &= check(
        f"language_info.version is {nodus_version}",
        lang_version == nodus_version,
        repr(lang_version),
    )

    print("\nKernel ready. Running tests...\n")

    # --- Test 1: Simple expression ---
    print("Test 1: Simple expression")
    stdout, _, error = run_cell(kc, "let x = 6 * 7\nprint(x)\n")
    all_pass &= check("no error", error is None, error)
    all_pass &= check("output is 42", "42" in stdout, repr(stdout))

    # --- Test 2: Variable persists to next cell ---
    print("\nTest 2: Variable persistence across cells")
    run_cell(kc, "let greeting = \"hello\"\n")
    stdout, _, error = run_cell(kc, "print(greeting)\n")
    all_pass &= check("no error", error is None, error)
    all_pass &= check("greeting visible", "hello" in stdout, repr(stdout))

    # --- Test 3: Function defined in one cell, called in next ---
    print("\nTest 3: Cross-cell function call")
    run_cell(kc, "fn square(n) {\n    return n * n\n}\n")
    stdout, _, error = run_cell(kc, "print(square(9))\n")
    all_pass &= check("no error", error is None, error)
    all_pass &= check("result is 81", "81" in stdout, repr(stdout))

    # --- Test 4: Syntax error returns error, server stays alive ---
    print("\nTest 4: Syntax error — server survives")
    _, _, error = run_cell(kc, "let x = }\n")
    all_pass &= check("error returned", error is not None, repr(error))
    stdout, _, error2 = run_cell(kc, "print(\"still alive\")\n")
    all_pass &= check("kernel still alive after error", error2 is None, error2)
    all_pass &= check("can print after error", "still alive" in stdout, repr(stdout))

    # --- Test 5: String interpolation ---
    print("\nTest 5: String interpolation")
    stdout, _, error = run_cell(kc, "let name = \"Nodus\"\nprint(\"Welcome to \\(name)!\")\n")
    all_pass &= check("no error", error is None, error)
    all_pass &= check("interpolation works", "Welcome to Nodus!" in stdout, repr(stdout))

    # --- Test 6: List and map operations ---
    print("\nTest 6: Lists and maps")
    stdout, _, error = run_cell(kc, "let nums = [10, 20, 30]\nprint(len(nums))\n")
    all_pass &= check("list len", "3" in stdout, repr(stdout))
    stdout, _, error = run_cell(kc, "let m = {\"a\": 99}\nprint(m[\"a\"])\n")
    all_pass &= check("map access", "99" in stdout, repr(stdout))

    # --- Test 7: Imports bind, and stay bound in later cells (#7) ---
    print("\nTest 7: Imports")
    stdout, _, error = run_cell(kc, "import \"std:strings\" as s\nprint(s.upper(\"abc\"))\n")
    all_pass &= check("no error", error is None, error)
    all_pass &= check("imported function ran", "ABC" in stdout, repr(stdout))
    stdout, _, error = run_cell(kc, "print(s.lower(\"XYZ\"))\n")
    all_pass &= check("import still bound in the next cell", "xyz" in stdout, repr(stdout))

    # --- Test 8: Runaway recursion is an error; the kernel survives (#1) ---
    print("\nTest 8: Runaway recursion")
    _, _, error = run_cell(kc, "fn f(n) {\n    return f(n + 1)\n}\nf(0)\n")
    all_pass &= check("stack overflow reported", error is not None and "overflow" in error, repr(error))
    stdout, _, error = run_cell(kc, "print(\"survived\")\n")
    all_pass &= check("kernel still alive", "survived" in stdout, repr(stdout))

    # --- Done ---
    print(f"\n{'='*40}")
    print(f"Result: {'ALL PASS' if all_pass else 'SOME FAILURES'}")

    kc.stop_channels()
    km.shutdown_kernel()
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
