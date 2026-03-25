#!/usr/bin/env python3
"""
KeyLogger - Educational Cybersecurity Tool
Simulates keystroke logging for learning and ethical hacking research.
For authorized/educational use ONLY.
"""

import os
import sys
import tty
import termios
import time
import datetime
import argparse
import threading
import signal
import select

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    class Fore:
        RED = GREEN = YELLOW = CYAN = WHITE = MAGENTA = ""
    class Style:
        RESET_ALL = BRIGHT = ""

BANNER = r"""
██╗  ██╗███████╗██╗   ██╗██╗      ██████╗  ██████╗  ██████╗ ███████╗██████╗ 
██║ ██╔╝██╔════╝╚██╗ ██╔╝██║     ██╔═══██╗██╔════╝ ██╔════╝ ██╔════╝██╔══██╗
█████╔╝ █████╗   ╚████╔╝ ██║     ██║   ██║██║  ███╗██║  ███╗█████╗  ██████╔╝
██╔═██╗ ██╔══╝    ╚██╔╝  ██║     ██║   ██║██║   ██║██║   ██║██╔══╝  ██╔══██╗
██║  ██╗███████╗   ██║   ███████╗╚██████╔╝╚██████╔╝╚██████╔╝███████╗██║  ██║
╚═╝  ╚═╝╚══════╝   ╚═╝   ╚══════╝ ╚═════╝  ╚═════╝  ╚═════╝ ╚══════╝╚═╝  ╚═╝
"""

def print_banner():
    print(Fore.RED + BANNER + Style.RESET_ALL)
    print(Fore.CYAN + "╔══════════════════════════════════════════════════════════════════╗")
    print("║       " + Fore.YELLOW + "KeyLogger v1.0  |  Educational Cybersecurity Tool" + Fore.CYAN + "       ║")
    print("║       " + Fore.GREEN + "Author : Ethical Hacking Intern Project             " + Fore.CYAN + "      ║")
    print("║       " + Fore.RED + "[!] For authorized / educational use ONLY           " + Fore.CYAN + "      ║")
    print("╚══════════════════════════════════════════════════════════════════╝" + Style.RESET_ALL)
    print()


SPECIAL_KEYS = {
    "\x1b[A": "[UP]",
    "\x1b[B": "[DOWN]",
    "\x1b[C": "[RIGHT]",
    "\x1b[D": "[LEFT]",
    "\x1b[H": "[HOME]",
    "\x1b[F": "[END]",
    "\x1b[2~": "[INSERT]",
    "\x1b[3~": "[DELETE]",
    "\x1b[5~": "[PAGE_UP]",
    "\x1b[6~": "[PAGE_DOWN]",
    "\x1bOP": "[F1]",
    "\x1bOQ": "[F2]",
    "\x1bOR": "[F3]",
    "\x1bOS": "[F4]",
    "\x1b[15~": "[F5]",
    "\x1b[17~": "[F6]",
    "\x1b[18~": "[F7]",
    "\x1b[19~": "[F8]",
    "\x1b[20~": "[F9]",
    "\x1b[21~": "[F10]",
    "\x1b[23~": "[F11]",
    "\x1b[24~": "[F12]",
    "\x7f": "[BACKSPACE]",
    "\x08": "[BACKSPACE]",
    "\t": "[TAB]",
    "\r": "\n[ENTER]\n",
    "\n": "\n[ENTER]\n",
    "\x1b": "[ESC]",
    "\x01": "[CTRL+A]",
    "\x02": "[CTRL+B]",
    "\x03": "[CTRL+C]",
    "\x04": "[CTRL+D]",
    "\x05": "[CTRL+E]",
    "\x06": "[CTRL+F]",
    "\x07": "[CTRL+G]",
    "\x0b": "[CTRL+K]",
    "\x0c": "[CTRL+L]",
    "\x0e": "[CTRL+N]",
    "\x0f": "[CTRL+O]",
    "\x10": "[CTRL+P]",
    "\x11": "[CTRL+Q]",
    "\x12": "[CTRL+R]",
    "\x13": "[CTRL+S]",
    "\x14": "[CTRL+T]",
    "\x15": "[CTRL+U]",
    "\x16": "[CTRL+V]",
    "\x17": "[CTRL+W]",
    "\x18": "[CTRL+X]",
    "\x19": "[CTRL+Y]",
    "\x1a": "[CTRL+Z]",
}


def read_char(fd, timeout=0.05):
    rlist, _, _ = select.select([fd], [], [], timeout)
    if not rlist:
        return None
    ch = os.read(fd, 1).decode("utf-8", errors="replace")
    if ch == "\x1b":
        buf = ch
        while True:
            rlist2, _, _ = select.select([fd], [], [], 0.05)
            if not rlist2:
                break
            nxt = os.read(fd, 1).decode("utf-8", errors="replace")
            buf += nxt
            if nxt.isalpha() or nxt == "~":
                break
        return buf
    return ch


class KeyLogger:
    def __init__(self, log_file: str, show_live: bool, duration: int):
        self.log_file = log_file
        self.show_live = show_live
        self.duration = duration
        self.key_count = 0
        self.special_key_count = 0
        self.start_time = None
        self.running = False
        self._lock = threading.Lock()
        self._file_handle = None

    def _open_log(self):
        self._file_handle = open(self.log_file, "a", encoding="utf-8")
        header = (
            f"\n{'='*60}\n"
            f"  KeyLogger Session Started\n"
            f"  Date/Time : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"  Log File  : {self.log_file}\n"
            f"{'='*60}\n"
        )
        self._file_handle.write(header)
        self._file_handle.flush()

    def _close_log(self):
        if self._file_handle:
            elapsed = time.time() - self.start_time
            footer = (
                f"\n{'='*60}\n"
                f"  Session Ended\n"
                f"  Duration       : {elapsed:.1f} seconds\n"
                f"  Keys Captured  : {self.key_count}\n"
                f"  Special Keys   : {self.special_key_count}\n"
                f"{'='*60}\n"
            )
            self._file_handle.write(footer)
            self._file_handle.flush()
            self._file_handle.close()
            self._file_handle = None

    def _format_key(self, raw: str):
        if raw in SPECIAL_KEYS:
            return SPECIAL_KEYS[raw], True
        if len(raw) == 1 and ord(raw) < 32:
            return f"[CTRL+{chr(ord(raw) + 64)}]", True
        if raw.startswith("\x1b"):
            return f"[ESC_SEQ:{raw.encode()}]", True
        return raw, False

    def _timer_thread(self):
        time.sleep(self.duration)
        if self.running:
            print(
                f"\n\n{Fore.YELLOW}[*] Session duration reached ({self.duration}s). Stopping...{Style.RESET_ALL}"
            )
            self.running = False

    def _stats_thread_fn(self):
        while self.running:
            time.sleep(10)
            if self.running:
                elapsed = time.time() - self.start_time
                print(
                    f"\n{Fore.CYAN}[STATS]{Style.RESET_ALL} "
                    f"Elapsed: {Fore.WHITE}{elapsed:.0f}s{Style.RESET_ALL} | "
                    f"Keys: {Fore.GREEN}{self.key_count}{Style.RESET_ALL} | "
                    f"Special: {Fore.YELLOW}{self.special_key_count}{Style.RESET_ALL}"
                )

    def start(self):
        self.running = True
        self.start_time = time.time()
        self._open_log()

        print(f"{Fore.GREEN}[+] Keylogger started successfully!{Style.RESET_ALL}")
        print(f"{Fore.CYAN}[*] Logging keystrokes to: {Fore.WHITE}{self.log_file}{Style.RESET_ALL}")
        if self.duration:
            print(f"{Fore.CYAN}[*] Session duration: {Fore.WHITE}{self.duration} seconds{Style.RESET_ALL}")
        print(f"{Fore.CYAN}[*] Press {Fore.RED}[CTRL+Q]{Fore.CYAN} to stop the logger{Style.RESET_ALL}")
        print(f"\n{Fore.WHITE}{'─'*60}{Style.RESET_ALL}")

        if self.show_live:
            print(f"\n{Fore.CYAN}[LIVE CAPTURE]{Style.RESET_ALL} "
                  f"({Fore.GREEN}regular keys{Style.RESET_ALL} | {Fore.YELLOW}special keys{Style.RESET_ALL}):\n")

        if self.duration:
            t = threading.Thread(target=self._timer_thread, daemon=True)
            t.start()

        st = threading.Thread(target=self._stats_thread_fn, daemon=True)
        st.start()

        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)

        try:
            tty.setraw(fd)
            while self.running:
                raw = read_char(fd, timeout=0.1)
                if raw is None:
                    continue

                if raw == "\x11":
                    break

                formatted, is_special = self._format_key(raw)

                with self._lock:
                    self.key_count += 1
                    if is_special:
                        self.special_key_count += 1

                    if self._file_handle:
                        self._file_handle.write(formatted)
                        self._file_handle.flush()

                    if self.show_live:
                        if is_special:
                            sys.stdout.write(Fore.YELLOW + formatted + Style.RESET_ALL)
                        else:
                            sys.stdout.write(Fore.GREEN + formatted + Style.RESET_ALL)
                        sys.stdout.flush()

        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
            self.running = False
            self._close_log()
            self._print_summary()

    def _print_summary(self):
        elapsed = time.time() - self.start_time
        dur_str = f"{elapsed:.1f}s"
        key_str = str(self.key_count)
        sp_str = str(self.special_key_count)
        pad = lambda s, n: s + " " * (n - len(s))

        print(f"\n\n{Fore.WHITE}{'─'*60}{Style.RESET_ALL}")
        print(f"\n{Fore.RED}[!] Keylogger Stopped{Style.RESET_ALL}")
        print(f"\n{Fore.CYAN}╔══════════════════════════════════════╗")
        print(f"║         SESSION SUMMARY               ║")
        print(f"╠══════════════════════════════════════╣")
        print(f"║  Duration     : {pad(dur_str, 21)}║")
        print(f"║  Total Keys   : {pad(key_str, 21)}║")
        print(f"║  Special Keys : {pad(sp_str, 21)}║")
        print(f"║  Log Saved    : {pad('Yes ✓', 21)}║")
        print(f"╚══════════════════════════════════════╝{Style.RESET_ALL}")
        print(f"\n{Fore.GREEN}[+] Log saved to: {Fore.WHITE}{self.log_file}{Style.RESET_ALL}\n")


def cmd_show_logs(log_file: str, lines: int):
    if not os.path.exists(log_file):
        print(f"{Fore.RED}[!] Log file not found: {log_file}{Style.RESET_ALL}")
        return

    print(f"{Fore.CYAN}[*] Reading log file: {Fore.WHITE}{log_file}{Style.RESET_ALL}")
    size = os.path.getsize(log_file)
    print(f"{Fore.CYAN}[*] File size: {Fore.WHITE}{size} bytes{Style.RESET_ALL}")
    print(f"\n{Fore.WHITE}{'─'*60}{Style.RESET_ALL}\n")

    with open(log_file, "r", encoding="utf-8") as f:
        content = f.read()

    if lines:
        all_lines = content.splitlines()
        content = "\n".join(all_lines[-lines:])

    print(content)
    print(f"\n{Fore.WHITE}{'─'*60}{Style.RESET_ALL}")
    print(f"\n{Fore.GREEN}[+] End of log{Style.RESET_ALL}\n")


def cmd_risks():
    print(Fore.RED + "╔══════════════════════════════════════════════════════════════════╗")
    print("║                  " + Fore.YELLOW + "⚠  RISK ANALYSIS REPORT  ⚠" + Fore.RED + "                      ║")
    print("╚══════════════════════════════════════════════════════════════════╝" + Style.RESET_ALL)

    print(f"""
{Fore.WHITE}[THREAT MODEL]{Style.RESET_ALL} Keystroke Logging Attack Vectors:

  {Fore.RED}[CRITICAL]{Style.RESET_ALL} Password Capture
             All typed passwords captured in plaintext — no encryption protection

  {Fore.RED}[CRITICAL]{Style.RESET_ALL} Financial Data Theft  
             Credit card numbers, PINs, bank credentials all exposed

  {Fore.RED}[HIGH]    {Style.RESET_ALL} Session Token Hijacking
             Auth tokens / API keys typed by developers captured

  {Fore.YELLOW}[MEDIUM]  {Style.RESET_ALL} Private Communications
             Chat messages, emails, confidential documents logged

  {Fore.YELLOW}[MEDIUM]  {Style.RESET_ALL} Corporate Espionage
             Source code, strategy docs, internal data exposed

  {Fore.GREEN}[LOW]     {Style.RESET_ALL} Behavioral Profiling
             Typing speed and patterns used for identity fingerprinting

{Fore.WHITE}{'─'*60}{Style.RESET_ALL}
{Fore.WHITE}[ATTACK DELIVERY]{Style.RESET_ALL} Common infection vectors:

  {Fore.CYAN}→{Style.RESET_ALL}  Phishing emails with trojanized attachments
  {Fore.CYAN}→{Style.RESET_ALL}  Malicious software downloads (cracked tools, fake apps)
  {Fore.CYAN}→{Style.RESET_ALL}  Physical access to unlocked/unattended machines
  {Fore.CYAN}→{Style.RESET_ALL}  Malicious browser extensions / JavaScript injections
  {Fore.CYAN}→{Style.RESET_ALL}  Supply chain attacks (compromised dependencies)
  {Fore.CYAN}→{Style.RESET_ALL}  Insider threats with local machine access

{Fore.WHITE}{'─'*60}{Style.RESET_ALL}
{Fore.WHITE}[DETECTION INDICATORS]{Style.RESET_ALL} Signs you may be keylogged:

  {Fore.YELLOW}!{Style.RESET_ALL}  Unusual processes running in background (Task Manager/ps aux)
  {Fore.YELLOW}!{Style.RESET_ALL}  Unknown log files created in temp/user directories
  {Fore.YELLOW}!{Style.RESET_ALL}  Antivirus alerts for suspicious keyboard hooks
  {Fore.YELLOW}!{Style.RESET_ALL}  Unexpected network traffic to unknown IPs
  {Fore.YELLOW}!{Style.RESET_ALL}  Accounts accessed from unknown locations (MFA alerts)

{Fore.WHITE}{'─'*60}{Style.RESET_ALL}
{Fore.WHITE}[MITIGATIONS]{Style.RESET_ALL} Defense strategies:

  {Fore.GREEN}✓{Style.RESET_ALL}  Use reputable Antivirus/EDR with behavioral detection
  {Fore.GREEN}✓{Style.RESET_ALL}  Enable Multi-Factor Authentication (MFA) on all accounts
  {Fore.GREEN}✓{Style.RESET_ALL}  Use virtual on-screen keyboards for sensitive logins
  {Fore.GREEN}✓{Style.RESET_ALL}  Keep OS and software fully patched and updated
  {Fore.GREEN}✓{Style.RESET_ALL}  Audit running processes regularly (ps, Task Manager)
  {Fore.GREEN}✓{Style.RESET_ALL}  Use a password manager — reduces manual password typing
  {Fore.GREEN}✓{Style.RESET_ALL}  Restrict physical access to machines
  {Fore.GREEN}✓{Style.RESET_ALL}  Monitor file system for new/suspicious log files
  {Fore.GREEN}✓{Style.RESET_ALL}  Use endpoint DLP solutions to detect data exfiltration
""")


def cmd_clear(log_file: str):
    if os.path.exists(log_file):
        confirm = input(f"{Fore.YELLOW}[?] Delete '{log_file}'? (yes/no): {Style.RESET_ALL}")
        if confirm.strip().lower() == "yes":
            os.remove(log_file)
            print(f"{Fore.GREEN}[+] Log file deleted successfully.{Style.RESET_ALL}")
        else:
            print(f"{Fore.CYAN}[*] Aborted. Log file kept.{Style.RESET_ALL}")
    else:
        print(f"{Fore.RED}[!] No log file found: {log_file}{Style.RESET_ALL}")


def main():
    parser = argparse.ArgumentParser(
        prog="keylogger.py",
        description="KeyLogger — Educational Cybersecurity Tool (Kali-style CLI)",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
COMMANDS:
  start     Start capturing keystrokes
  logs      View the captured log file
  risks     Show risk analysis report
  clear     Delete the log file

EXAMPLES:
  python keylogger.py start                      # Start with defaults
  python keylogger.py start -o mylog.txt -l      # Live output, custom file
  python keylogger.py start -t 60                # Auto-stop after 60 seconds
  python keylogger.py logs                       # View full log
  python keylogger.py logs -n 30                 # View last 30 lines
  python keylogger.py risks                      # Risk analysis
  python keylogger.py clear                      # Delete log file

STOP KEY: CTRL+Q
        """,
    )

    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    start_p = subparsers.add_parser("start", help="Start the keylogger session")
    start_p.add_argument("-o", "--output", default="keylog_output.txt", metavar="FILE",
                         help="Output log file (default: keylog_output.txt)")
    start_p.add_argument("-l", "--live", action="store_true",
                         help="Show keystrokes live in terminal")
    start_p.add_argument("-t", "--time", type=int, default=0, metavar="SECS",
                         help="Auto-stop after N seconds (0 = manual stop with CTRL+Q)")

    logs_p = subparsers.add_parser("logs", help="View captured keylog file")
    logs_p.add_argument("-f", "--file", default="keylog_output.txt", metavar="FILE",
                        help="Log file to read (default: keylog_output.txt)")
    logs_p.add_argument("-n", "--lines", type=int, default=0, metavar="N",
                        help="Show last N lines (0 = all)")

    subparsers.add_parser("risks", help="Show risk analysis report")

    clear_p = subparsers.add_parser("clear", help="Delete the keylog file")
    clear_p.add_argument("-f", "--file", default="keylog_output.txt", metavar="FILE",
                         help="Log file to delete")

    print_banner()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        print(f"\n{Fore.YELLOW}[*] Tip: Use 'python keylogger.py start -l' to begin with live output{Style.RESET_ALL}\n")
        return

    if args.command == "start":
        print(f"{Fore.YELLOW}[!] DISCLAIMER: This tool is for authorized educational use only.{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}[!] Unauthorized use is illegal and unethical.{Style.RESET_ALL}\n")
        confirm = input(f"{Fore.CYAN}[?] Confirm authorized/educational use? (yes/no): {Style.RESET_ALL}")
        if confirm.strip().lower() != "yes":
            print(f"{Fore.RED}[!] Aborted.{Style.RESET_ALL}\n")
            return

        logger = KeyLogger(
            log_file=args.output,
            show_live=args.live,
            duration=args.time,
        )

        def handle_signal(sig, frame):
            logger.running = False

        signal.signal(signal.SIGINT, handle_signal)
        signal.signal(signal.SIGTERM, handle_signal)

        logger.start()

    elif args.command == "logs":
        cmd_show_logs(args.file, args.lines)

    elif args.command == "risks":
        cmd_risks()

    elif args.command == "clear":
        cmd_clear(args.file)


if __name__ == "__main__":
    main()
