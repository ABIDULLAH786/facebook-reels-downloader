"""
Facebook Reels Downloader - Desktop GUI

A point-and-click front end for reels.py, for people who don't want to use
the command line. Run it with:

    python gui.py

It shells out to reels.py exactly as the command line would, so the two
stay in sync automatically.
"""
import os
import queue
import signal
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
REELS_SCRIPT = os.path.join(HERE, "reels.py")

# Printed by reels.py right before it waits for the user to press Enter.
# (Not the input() prompt text itself - that has no trailing newline, so a
# line-based reader can never see it arrive.)
LOGIN_PROMPT_MARKER = "When the page is ready, come back here"
# Printed right after the login pause ends and scrolling/collecting begins.
SCANNING_STARTED_MARKER = "Scrolling to load every reel"
# Printed when scanning stops, either on its own or because the user said so.
SCANNING_DONE_MARKERS = (
    "Reached the bottom of the page",
    "Stopping scan now",
)


class ReelsGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Facebook Reels Downloader")
        self.root.geometry("760x640")
        self.root.minsize(640, 480)

        self.process = None
        self.log_queue = queue.Queue()
        self.waiting_for_login = False

        self._build_widgets()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._poll_log_queue)

    # ---------------------------------------------------------------- UI --

    def _build_widgets(self):
        pad = {"padx": 10, "pady": 6}

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="x", padx=10, pady=(10, 0))

        download_tab = ttk.Frame(notebook)
        csv_tab = ttk.Frame(notebook)
        notebook.add(download_tab, text="Download reels")
        notebook.add(csv_tab, text="Re-download from a saved list")

        # --- Tab 1: normal download -----------------------------------
        ttk.Label(download_tab, text="Channel name (just a label for your files, e.g. sight_twist):").grid(
            row=0, column=0, sticky="w", **pad)
        self.channel_entry = ttk.Entry(download_tab)
        self.channel_entry.grid(row=1, column=0, columnspan=2, sticky="ew", **pad)

        ttk.Label(download_tab, text="Facebook page or reels URL (paste it, quotes not needed here):").grid(
            row=2, column=0, sticky="w", **pad)
        self.url_entry = ttk.Entry(download_tab)
        self.url_entry.grid(row=3, column=0, columnspan=2, sticky="ew", **pad)

        self.dated_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            download_tab,
            text="Name files by upload date (DDMMYYYY_channel_id.mp4)",
            variable=self.dated_var,
        ).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        self.start_button = ttk.Button(download_tab, text="Download Reels", command=self._start_download)
        self.start_button.grid(row=5, column=0, sticky="w", **pad)

        download_tab.columnconfigure(0, weight=1)
        download_tab.columnconfigure(1, weight=1)

        # --- Tab 2: re-download from CSV --------------------------------
        ttk.Label(csv_tab, text="Channel name (must match the one used originally):").grid(
            row=0, column=0, sticky="w", **pad)
        self.csv_channel_entry = ttk.Entry(csv_tab)
        self.csv_channel_entry.grid(row=1, column=0, columnspan=2, sticky="ew", **pad)

        ttk.Label(csv_tab, text="Saved list (CSV) of reel links:").grid(row=2, column=0, sticky="w", **pad)
        self.csv_path_entry = ttk.Entry(csv_tab)
        self.csv_path_entry.grid(row=3, column=0, sticky="ew", **pad)
        ttk.Button(csv_tab, text="Browse...", command=self._browse_csv).grid(row=3, column=1, sticky="w", **pad)

        self.dated_var_csv = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            csv_tab,
            text="Name files by upload date (DDMMYYYY_channel_id.mp4)",
            variable=self.dated_var_csv,
        ).grid(row=4, column=0, columnspan=2, sticky="w", **pad)

        self.start_csv_button = ttk.Button(csv_tab, text="Download From List", command=self._start_csv_download)
        self.start_csv_button.grid(row=5, column=0, sticky="w", **pad)

        csv_tab.columnconfigure(0, weight=1)

        # --- Shared controls below the tabs ------------------------------
        controls_row1 = ttk.Frame(self.root)
        controls_row1.pack(fill="x", padx=10, pady=(10, 0))

        self.continue_button = ttk.Button(
            controls_row1,
            text="I've logged in in Chrome - Continue",
            command=self._send_continue,
            state="disabled",
        )
        self.continue_button.pack(side="left")

        self.scanning_done_button = ttk.Button(
            controls_row1,
            text="Scanning Complete - Download Now",
            command=self._send_scanning_done,
            state="disabled",
        )
        self.scanning_done_button.pack(side="left", padx=(8, 0))

        self.open_folder_button = ttk.Button(
            controls_row1, text="Open Output Folder", command=self._open_output_folder, state="disabled"
        )
        self.open_folder_button.pack(side="right")

        controls_row2 = ttk.Frame(self.root)
        controls_row2.pack(fill="x", padx=10, pady=(8, 0))

        self.cancel_button = ttk.Button(controls_row2, text="Cancel", command=self._cancel, state="disabled")
        self.cancel_button.pack(side="left")

        self.copy_log_button = ttk.Button(controls_row2, text="Copy Log", command=self._copy_log)
        self.copy_log_button.pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Idle.")
        ttk.Label(self.root, textvariable=self.status_var, anchor="w").pack(fill="x", padx=12, pady=(6, 0))

        log_frame = ttk.Frame(self.root)
        log_frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.log_text = tk.Text(log_frame, wrap="word", state="disabled", bg="#111", fg="#ddd")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # ------------------------------------------------------------ helpers --

    def _browse_csv(self):
        path = filedialog.askopenfilename(
            title="Select the saved CSV list",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialdir=os.path.join(HERE, "output"),
        )
        if path:
            self.csv_path_entry.delete(0, tk.END)
            self.csv_path_entry.insert(0, path)

    def _append_log(self, text):
        self.log_text.configure(state="normal")
        self.log_text.insert("end", text)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_running_state(self, running):
        state = "disabled" if running else "normal"
        self.start_button.configure(state=state)
        self.start_csv_button.configure(state=state)
        self.cancel_button.configure(state="normal" if running else "disabled")
        if not running:
            self.continue_button.configure(state="disabled")
            self.scanning_done_button.configure(state="disabled")

    # -------------------------------------------------------- start/stop --

    def _start_download(self):
        channel = self.channel_entry.get().strip()
        url = self.url_entry.get().strip()
        if not channel or not url:
            messagebox.showerror("Missing info", "Please fill in both the channel name and the URL.")
            return
        args = [channel, url]
        if self.dated_var.get():
            args.append("--dated-filenames")
        self._run_reels(args, channel)

    def _start_csv_download(self):
        channel = self.csv_channel_entry.get().strip()
        csv_path = self.csv_path_entry.get().strip()
        if not channel or not csv_path:
            messagebox.showerror("Missing info", "Please fill in the channel name and pick a CSV file.")
            return
        if not os.path.isfile(csv_path):
            messagebox.showerror("Not found", f"Can't find that file:\n{csv_path}")
            return
        args = [channel, "--from-csv", csv_path]
        if self.dated_var_csv.get():
            args.append("--dated-filenames")
        self._run_reels(args, channel)

    def _run_reels(self, args, channel):
        if self.process is not None:
            messagebox.showinfo("Busy", "A download is already running.")
            return

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.current_channel = channel
        self.status_var.set("Starting Chrome - a browser window will open shortly...")
        self._set_running_state(True)

        # -u: unbuffered stdout/stderr. Without it, Python fully buffers output
        # when it isn't connected to a real terminal (exactly our case here),
        # so the log would only show up in unpredictable chunks instead of
        # live, and quick status changes could be missed entirely.
        cmd = [sys.executable, "-u", REELS_SCRIPT] + args
        # Put reels.py (and the Chrome/chromedriver it spawns) in their own
        # process group/job, so Cancel or closing this window can kill the
        # whole tree in one shot instead of leaving an orphaned Chrome behind
        # that locks the profile for next time.
        extra_kwargs = {}
        if sys.platform.startswith("win"):
            extra_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            extra_kwargs["start_new_session"] = True
        self.process = subprocess.Popen(
            cmd,
            cwd=HERE,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            **extra_kwargs,
        )
        self.waiting_for_login = False
        thread = threading.Thread(target=self._read_process_output, daemon=True)
        thread.start()

    def _read_process_output(self):
        proc = self.process
        try:
            for line in iter(proc.stdout.readline, ""):
                if not line:
                    break
                self.log_queue.put(("line", line))
                if LOGIN_PROMPT_MARKER in line:
                    self.log_queue.put(("await_login", None))
                elif SCANNING_STARTED_MARKER in line:
                    self.log_queue.put(("scanning_started", None))
                elif any(marker in line for marker in SCANNING_DONE_MARKERS):
                    self.log_queue.put(("scanning_done", None))
            proc.stdout.close()
            returncode = proc.wait()
        except Exception as exc:  # the worker thread must never crash silently
            self.log_queue.put(("line", f"\n[GUI error] {exc}\n"))
            returncode = -1
        self.log_queue.put(("done", returncode))

    def _poll_log_queue(self):
        try:
            while True:
                kind, payload = self.log_queue.get_nowait()
                if kind == "line":
                    self._append_log(payload)
                elif kind == "await_login":
                    self.waiting_for_login = True
                    self.continue_button.configure(state="normal")
                    self.status_var.set(
                        "Log in to Facebook in the Chrome window that opened, then click "
                        "\"I've logged in - Continue\" below."
                    )
                elif kind == "scanning_started":
                    self.continue_button.configure(state="disabled")
                    self.scanning_done_button.configure(state="normal")
                    self.status_var.set(
                        "Scrolling and collecting reels. Scroll the Chrome window yourself if "
                        "you like, then click \"Scanning Complete - Download Now\" whenever "
                        "you're ready (or just wait - it'll stop on its own at the bottom)."
                    )
                elif kind == "scanning_done":
                    self.scanning_done_button.configure(state="disabled")
                    self.status_var.set("Scanning done - downloading now. This can take a while...")
                elif kind == "done":
                    self._on_process_done(payload)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_log_queue)

    def _on_process_done(self, returncode):
        self.process = None
        self._set_running_state(False)
        self.open_folder_button.configure(state="normal")
        if returncode == 0:
            self.status_var.set(f"Done. Videos saved in output/{getattr(self, 'current_channel', '')}/")
        else:
            self.status_var.set("Stopped with an error - see the log above for details.")

    def _send_continue(self):
        self._send_stdin_line()
        self.continue_button.configure(state="disabled")
        self.waiting_for_login = False
        self.status_var.set("Starting to scroll and collect reels...")

    def _send_scanning_done(self):
        self._send_stdin_line()
        self.scanning_done_button.configure(state="disabled")
        self.status_var.set("Stopping scan - downloading what's been found so far...")

    def _send_stdin_line(self):
        if self.process is not None and self.process.stdin is not None:
            try:
                self.process.stdin.write("\n")
                self.process.stdin.flush()
            except OSError:
                pass

    def _kill_process_tree(self):
        """Kill reels.py and everything it spawned (chromedriver, Chrome and
        its helper processes) - not just the one Python process. Without this,
        Chrome is left running and locks the profile for the next attempt."""
        proc = self.process
        if proc is None:
            return
        try:
            if sys.platform.startswith("win"):
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                )
            else:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except (ProcessLookupError, OSError):
            pass
        try:
            proc.wait(timeout=5)
        except Exception:
            pass

    def _cancel(self):
        if self.process is not None:
            self._kill_process_tree()
            self._append_log("\n[Cancelled by user - Chrome closed too]\n")
            self.status_var.set("Cancelled.")
        self._set_running_state(False)
        self.process = None

    def _copy_log(self):
        content = self.log_text.get("1.0", "end-1c")
        self.root.clipboard_clear()
        self.root.clipboard_append(content)
        self.status_var.set("Log copied to clipboard - paste it wherever you need it.")

    def _open_output_folder(self):
        channel = getattr(self, "current_channel", "") or ""
        folder = os.path.join(HERE, "output", channel) if channel else os.path.join(HERE, "output")
        if not os.path.isdir(folder):
            folder = os.path.join(HERE, "output")
        if not os.path.isdir(folder):
            messagebox.showinfo("Not found", "No output folder yet - run a download first.")
            return
        if sys.platform.startswith("win"):
            os.startfile(folder)  # noqa: S606 - user-triggered, local path only
        elif sys.platform == "darwin":
            subprocess.Popen(["open", folder])
        else:
            subprocess.Popen(["xdg-open", folder])

    def _on_close(self):
        if self.process is not None:
            if not messagebox.askyesno("Download running", "A download is still running. Quit anyway?"):
                return
            self._kill_process_tree()
        self.root.destroy()


def main():
    root = tk.Tk()
    ReelsGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
