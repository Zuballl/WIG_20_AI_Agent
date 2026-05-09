import requests
import sys
import time
from wig20_agent.core.config import settings

GREEN = "\033[92m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"
BOLD = "\033[1m"


def type_writer(text: str):
    for char in text:
        sys.stdout.write(char)
        sys.stdout.flush()
        time.sleep(0.01)
    print()


def run_cli():
    print(f"{BOLD}{GREEN}=========================================={RESET}")
    print(f"{BOLD}{GREEN}   WIG20 INTELLIGENT AGENT v1.0 (ONLINE)   {RESET}")
    print(f"{BOLD}{GREEN}=========================================={RESET}")
    print(f"{YELLOW}Connected to system... Type 'exit' to quit.{RESET}\n")

    while True:
        try:
            user_input = input(f"{CYAN}YOU >> {RESET}")
            if user_input.lower() in ["exit", "quit"]:
                print(f"{RED}Closing session... Goodbye!{RESET}")
                break

            if not user_input.strip():
                continue

            print(f"{YELLOW}[System]: Analyzing query and searching database...{RESET}")

            response = requests.post(settings.api_url, json={"prompt": user_input}, timeout=30)
            response.raise_for_status()
            data = response.json()

            ai_response = data.get("response", "No response.")
            used_context = data.get("used_context", "")

            if "Found" in used_context:
                print(f"\n{BOLD}[DATABASE DEBUG]:{RESET} {used_context}")
            else:
                print(f"\n{BOLD}[DATABASE DEBUG]:{RESET} No data found in database.")

            print(f"\n{GREEN}AGENT >> {RESET}", end="")
            type_writer(ai_response)
            print("-" * 50)
        except requests.exceptions.ConnectionError:
            print(f"{RED}ERROR: Cannot connect to API. Is Docker running?{RESET}")
        except KeyboardInterrupt:
            print(f"\n{RED}Interrupted.{RESET}")
            break
        except Exception as exc:
            print(f"{RED}ERROR: {exc}{RESET}")
