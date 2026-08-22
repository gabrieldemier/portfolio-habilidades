"""
Terminal Calculator - A Modern CLI Calculator
Features: Basic ops, scientific functions, history, memory, expression parsing
"""

import math
import re
import json
import os
from datetime import datetime
from enum import Enum
from typing import Optional

class Color:
    """ANSI color codes for terminal styling."""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    UNDERLINE = '\033[4m'
    RESET = '\033[0m'

class Operation(Enum):
    """Supported operations."""
    ADD = "+"
    SUBTRACT = "-"
    MULTIPLY = "*"
    DIVIDE = "/"
    POWER = "^"
    MODULO = "%"
    SQRT = "sqrt"
    SIN = "sin"
    COS = "cos"
    TAN = "tan"
    LOG = "log"
    LN = "ln"
    FACTORIAL = "!"
    ABS = "abs"

class CalculatorError(Exception):
    """Custom exception for calculator errors."""
    pass

class HistoryEntry:
    """Represents a calculation history entry."""

    def __init__(self, expression: str, result: float):
        self.expression = expression
        self.result = result
        self.timestamp = datetime.now()

    def to_dict(self) -> dict:
        return {
            "expression": self.expression,
            "result": self.result,
            "timestamp": self.timestamp.isoformat()
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'HistoryEntry':
        entry = cls(data["expression"], data["result"])
        entry.timestamp = datetime.fromisoformat(data["timestamp"])
        return entry

class Calculator:
    """Main calculator class with all operations."""

    HISTORY_FILE = "calc_history.json"
    MAX_HISTORY = 50

    def __init__(self):
        self.history: list[HistoryEntry] = []
        self.memory: float = 0.0
        self.last_result: float = 0.0
        self.angle_mode: str = "degrees"  # degrees or radians
        self._load_history()

    def _load_history(self):
        """Load history from file."""
        if os.path.exists(self.HISTORY_FILE):
            try:
                with open(self.HISTORY_FILE, 'r') as f:
                    data = json.load(f)
                    self.history = [HistoryEntry.from_dict(e) for e in data]
            except (json.JSONDecodeError, KeyError):
                self.history = []

    def _save_history(self):
        """Save history to file."""
        with open(self.HISTORY_FILE, 'w') as f:
            json.dump([e.to_dict() for e in self.history], f, indent=2)

    def _add_to_history(self, expression: str, result: float):
        """Add entry to history."""
        entry = HistoryEntry(expression, result)
        self.history.append(entry)
        if len(self.history) > self.MAX_HISTORY:
            self.history.pop(0)
        self._save_history()

    def _to_radians(self, value: float) -> float:
        """Convert to radians if in degree mode."""
        if self.angle_mode == "degrees":
            return math.radians(value)
        return value

    def _from_radians(self, value: float) -> float:
        """Convert from radians if in degree mode."""
        if self.angle_mode == "degrees":
            return math.degrees(value)
        return value

    def add(self, a: float, b: float) -> float:
        """Add two numbers."""
        return a + b

    def subtract(self, a: float, b: float) -> float:
        """Subtract b from a."""
        return a - b

    def multiply(self, a: float, b: float) -> float:
        """Multiply two numbers."""
        return a * b

    def divide(self, a: float, b: float) -> float:
        """Divide a by b."""
        if b == 0:
            raise CalculatorError("Division by zero")
        return a / b

    def power(self, base: float, exponent: float) -> float:
        """Raise base to exponent."""
        try:
            return math.pow(base, exponent)
        except ValueError as e:
            raise CalculatorError(f"Invalid power operation: {e}")

    def modulo(self, a: float, b: float) -> float:
        """Calculate a modulo b."""
        if b == 0:
            raise CalculatorError("Modulo by zero")
        return a % b

    def sqrt(self, value: float) -> float:
        """Calculate square root."""
        if value < 0:
            raise CalculatorError("Cannot calculate square root of negative number")
        return math.sqrt(value)

    def sin(self, value: float) -> float:
        """Calculate sine."""
        return math.sin(self._to_radians(value))

    def cos(self, value: float) -> float:
        """Calculate cosine."""
        return math.cos(self._to_radians(value))

    def tan(self, value: float) -> float:
        """Calculate tangent."""
        rad = self._to_radians(value)
        cos_val = math.cos(rad)
        if abs(cos_val) < 1e-10:
            raise CalculatorError("Tangent undefined at this angle")
        return math.tan(rad)

    def log(self, value: float) -> float:
        """Calculate base-10 logarithm."""
        if value <= 0:
            raise CalculatorError("Logarithm requires positive number")
        return math.log10(value)

    def ln(self, value: float) -> float:
        """Calculate natural logarithm."""
        if value <= 0:
            raise CalculatorError("Logarithm requires positive number")
        return math.log(value)

    def factorial(self, value: float) -> float:
        """Calculate factorial."""
        if value < 0:
            raise CalculatorError("Factorial requires non-negative number")
        if not float(value).is_integer():
            raise CalculatorError("Factorial requires integer")
        if value > 170:
            raise CalculatorError("Number too large for factorial")
        return math.factorial(int(value))

    def absolute(self, value: float) -> float:
        """Calculate absolute value."""
        return abs(value)

    def evaluate(self, expression: str) -> float:
        """Evaluate a mathematical expression."""
        # Replace special tokens
        expr = expression.strip()

        # Handle constants
        expr = expr.replace("pi", str(math.pi))
        expr = expr.replace("e", str(math.e))
        expr = expr.replace("ans", str(self.last_result))

        # Handle memory
        expr = expr.replace("M", str(self.memory))

        # Handle scientific functions
        func_patterns = [
            (r'sqrt\(([^)]+)\)', self.sqrt),
            (r'sin\(([^)]+)\)', self.sin),
            (r'cos\(([^)]+)\)', self.cos),
            (r'tan\(([^)]+)\)', self.tan),
            (r'log\(([^)]+)\)', self.log),
            (r'ln\(([^)]+)\)', self.ln),
            (r'abs\(([^)]+)\)', self.absolute),
        ]

        for pattern, func in func_patterns:
            match = re.search(pattern, expr)
            while match:
                inner = match.group(1)
                inner_result = self._evaluate_simple(inner)
                result = func(inner_result)
                expr = expr[:match.start()] + str(result) + expr[match.end():]
                match = re.search(pattern, expr)

        # Handle factorial
        fact_match = re.search(r'(\d+\.?\d*)!', expr)
        while fact_match:
            value = float(fact_match.group(1))
            result = self.factorial(value)
            expr = expr[:fact_match.start()] + str(result) + expr[fact_match.end():]
            fact_match = re.search(r'(\d+\.?\d*)!', expr)

        # Handle power (^) - replace with **
        expr = expr.replace("^", "**")

        # Evaluate the expression
        result = self._evaluate_simple(expr)
        return result

    def _evaluate_simple(self, expr: str) -> float:
        """Evaluate a simple expression safely."""
        # Only allow safe characters
        allowed = set('0123456789.+-*/%() **')
        if not all(c in allowed for c in expr.replace(' ', '')):
            raise CalculatorError("Invalid characters in expression")

        try:
            # Use eval with restricted globals
            result = eval(expr, {"__builtins__": {}}, {})
            return float(result)
        except SyntaxError:
            raise CalculatorError("Invalid expression syntax")
        except ZeroDivisionError:
            raise CalculatorError("Division by zero")
        except Exception as e:
            raise CalculatorError(f"Evaluation error: {e}")

    def clear_history(self):
        """Clear calculation history."""
        self.history = []
        self._save_history()

    def clear_memory(self):
        """Clear memory."""
        self.memory = 0.0

    def store_to_memory(self, value: float):
        """Store value to memory."""
        self.memory = value

    def recall_memory(self) -> float:
        """Recall value from memory."""
        return self.memory

    def add_to_memory(self, value: float):
        """Add value to memory."""
        self.memory += value

    def subtract_from_memory(self, value: float):
        """Subtract value from memory."""
        self.memory -= value

    def toggle_angle_mode(self):
        """Toggle between degrees and radians."""
        self.angle_mode = "radians" if self.angle_mode == "degrees" else "degrees"
        return self.angle_mode

class CalculatorUI:
    """Terminal UI for the calculator."""

    def __init__(self):
        self.calc = Calculator()
        self.running = True

    def clear_screen(self):
        """Clear the terminal screen."""
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self):
        """Print the calculator header."""
        print(f"""
{Color.CYAN}{Color.BOLD}╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ██████╗ █████╗ ██╗      ██████╗██╗   ██╗██╗      █████╗  ║
║  ██╔════╝██╔══██╗██║     ██╔════╝██║   ██║██║     ██╔══██╗ ║
║  ██║     ███████║██║     ██║     ██║   ██║██║     ███████║ ║
║  ██║     ██╔══██║██║     ██║     ██║   ██║██║     ██╔══██║ ║
║  ╚██████╗██║  ██║███████╗╚██████╗╚██████╔╝███████╗██║  ██║ ║
║   ╚═════╝╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═════╝ ╚══════╝╚═╝  ╚═╝  ║
║                                                              ║
║          {Color.GREEN}Advanced Terminal Calculator v2.0{Color.CYAN}                   ║
╚══════════════════════════════════════════════════════════════╝{Color.RESET}""")

    def print_menu(self):
        """Print the main menu."""
        print(f"""
{Color.YELLOW}{Color.BOLD}┌─────────────────────────────────────────────────────────────┐
│  OPERATIONS                                                 │
├─────────────────────────────────────────────────────────────┤
│  {Color.GREEN}Basic:{Color.YELLOW}    +  -  *  /  ^  %                                  │
│  {Color.GREEN}Scientific:{Color.YELLOW}  sqrt()  sin()  cos()  tan()  log()  ln()     │
│  {Color.GREEN}Other:{Color.YELLOW}    ! (factorial)  abs()  pi  e                  │
├─────────────────────────────────────────────────────────────┤
│  {Color.CYAN}COMMANDS:{Color.YELLOW}                                                    │
│    {Color.GREEN}history{Color.YELLOW}  - Show calculation history                       │
│    {Color.GREEN}clear{Color.YELLOW}   - Clear screen                                 │
│    {Color.GREEN}mode{Color.YELLOW}    - Toggle degrees/radians                       │
│    {Color.GREEN}help{Color.YELLOW}    - Show detailed help                            │
│    {Color.GREEN}quit{Color.YELLOW}    - Exit calculator                              │
├─────────────────────────────────────────────────────────────┤
│  {Color.CYAN}MEMORY:{Color.YELLOW}                                                      │
│    {Color.GREEN}MS{Color.YELLOW} <val>  - Store to memory                            │
│    {Color.GREEN}MR{Color.YELLOW}       - Recall memory                               │
│    {Color.GREEN}M+{Color.YELLOW} <val>  - Add to memory                              │
│    {Color.GREEN}M-{Color.YELLOW} <val>  - Subtract from memory                       │
│    {Color.GREEN}MC{Color.YELLOW}       - Clear memory                                │
└─────────────────────────────────────────────────────────────┘{Color.RESET}""")

    def print_prompt(self):
        """Print the input prompt."""
        mode_indicator = f"{Color.DIM}[{self.calc.angle_mode[:3].upper()}]{Color.RESET}"
        mem_indicator = f"{Color.DIM}[M:{self.calc.memory:.4g}]{Color.RESET}" if self.calc.memory != 0 else ""
        print(f"\n{Color.GREEN}┌─{mode_indicator}{mem_indicator}")
        print(f"└─▶ {Color.RESET}", end="")

    def format_result(self, value: float) -> str:
        """Format result for display."""
        if value == float('inf'):
            return f"{Color.RED}∞ (Infinity){Color.RESET}"
        elif value == float('-inf'):
            return f"{Color.RED}-∞ (Negative Infinity){Color.RESET}"

        # Format based on magnitude
        if abs(value) >= 1e10 or (abs(value) < 1e-4 and value != 0):
            return f"{Color.BOLD}{value:.6e}{Color.RESET}"
        elif value == int(value) and abs(value) < 1e15:
            return f"{Color.BOLD}{int(value)}{Color.RESET}"
        else:
            return f"{Color.BOLD}{value:.10g}{Color.RESET}"

    def show_history(self):
        """Display calculation history."""
        if not self.calc.history:
            print(f"\n{Color.YELLOW}No history yet.{Color.RESET}")
            return

        print(f"\n{Color.CYAN}{Color.BOLD}┌─────────────────────────────────────────────────────────────┐")
        print(f"│  CALCULATION HISTORY                                       │")
        print(f"├─────────────────────────────────────────────────────────────┤{Color.RESET}")

        for i, entry in enumerate(self.calc.history[-10:], 1):
            time_str = entry.timestamp.strftime("%H:%M:%S")
            print(f"  {Color.DIM}{time_str}{Color.RESET}  {entry.expression:<35} = {self.format_result(entry.result)}")

        print(f"{Color.CYAN}└─────────────────────────────────────────────────────────────┘{Color.RESET}")

    def show_help(self):
        """Display detailed help."""
        help_text = f"""
{Color.CYAN}{Color.BOLD}╔══════════════════════════════════════════════════════════════╗
║  HELP & DOCUMENTATION                                        ║
╚══════════════════════════════════════════════════════════════╝{Color.RESET}

{Color.YELLOW}{Color.BOLD}BASIC OPERATIONS:{Color.RESET}
  • Addition:        5 + 3          → 8
  • Subtraction:     10 - 4         → 6
  • Multiplication:  6 * 7          → 42
  • Division:        15 / 4         → 3.75
  • Power:           2 ^ 10         → 1024
  • Modulo:          17 % 5         → 2

{Color.YELLOW}{Color.BOLD}SCIENTIFIC FUNCTIONS:{Color.RESET}
  • Square root:     sqrt(144)      → 12
  • Sine:            sin(30)        → 0.5 (degrees)
  • Cosine:          cos(60)        → 0.5 (degrees)
  • Tangent:         tan(45)        → 1
  • Log base 10:     log(100)       → 2
  • Natural log:     ln(e)          → 1
  • Factorial:       5!             → 120
  • Absolute:        abs(-7)        → 7

{Color.YELLOW}{Color.BOLD}CONSTANTS:{Color.RESET}
  • pi               → 3.14159265...
  • e                → 2.71828182...
  • ans              → Last result

{Color.YELLOW}{Color.BOLD}MEMORY OPERATIONS:{Color.RESET}
  • MS <value>       Store value to memory
  • MR               Recall memory value
  • M+ <value>       Add to memory
  • M- <value>       Subtract from memory
  • MC               Clear memory

{Color.YELLOW}{Color.BOLD}TIPS:{Color.RESET}
  • Use parentheses for complex expressions: (2 + 3) * 4
  • Chain operations: 2 + 3 * 4 - 1
  • Use 'ans' to reference the last result
  • Toggle angle mode with 'mode' command
"""
        print(help_text)

    def handle_memory_command(self, cmd: str) -> Optional[float]:
        """Handle memory commands. Returns value if MR, None otherwise."""
        parts = cmd.strip().split()

        if not parts:
            return None

        command = parts[0].upper()

        if command == "MR":
            return self.calc.recall_memory()

        elif command == "MC":
            self.calc.clear_memory()
            print(f"{Color.GREEN}Memory cleared.{Color.RESET}")
            return None

        elif command in ("MS", "M+", "M-"):
            if len(parts) < 2:
                print(f"{Color.RED}Usage: {command} <value>{Color.RESET}")
                return None

            try:
                value = float(parts[1])
                if command == "MS":
                    self.calc.store_to_memory(value)
                    print(f"{Color.GREEN}Stored {value} to memory.{Color.RESET}")
                elif command == "M+":
                    self.calc.add_to_memory(value)
                    print(f"{Color.GREEN}Added {value} to memory. (M = {self.calc.memory}){Color.RESET}")
                elif command == "M-":
                    self.calc.subtract_from_memory(value)
                    print(f"{Color.RED}Subtracted {value} from memory. (M = {self.calc.memory}){Color.RESET}")
            except ValueError:
                print(f"{Color.RED}Invalid value.{Color.RESET}")

        return None

    def run(self):
        """Main calculator loop."""
        self.clear_screen()
        self.print_header()
        self.print_menu()

        while self.running:
            self.print_prompt()

            try:
                user_input = input().strip()
            except (EOFError, KeyboardInterrupt):
                print(f"\n\n{Color.YELLOW}Goodbye!{Color.RESET}")
                break

            if not user_input:
                continue

            # Handle commands
            lower_input = user_input.lower()

            if lower_input == "quit" or lower_input == "exit":
                print(f"\n{Color.YELLOW}Thanks for using Calculator! Goodbye!{Color.RESET}")
                self.running = False

            elif lower_input == "clear" or lower_input == "cls":
                self.clear_screen()
                self.print_header()

            elif lower_input == "history":
                self.show_history()

            elif lower_input == "help":
                self.show_help()

            elif lower_input == "mode":
                new_mode = self.calc.toggle_angle_mode()
                print(f"{Color.GREEN}Angle mode: {new_mode}{Color.RESET}")

            elif lower_input.startswith(("ms", "mr", "mc", "m+", "m-")):
                result = self.handle_memory_command(user_input)
                if result is not None:
                    print(f"{Color.CYAN}Memory: {self.format_result(result)}{Color.RESET}")

            else:
                # Evaluate expression
                try:
                    result = self.calc.evaluate(user_input)
                    self.calc.last_result = result
                    self.calc._add_to_history(user_input, result)
                    print(f"{Color.GREEN}  = {self.format_result(result)}{Color.RESET}")
                except CalculatorError as e:
                    print(f"{Color.RED}  ✗ Error: {e}{Color.RESET}")
                except Exception as e:
                    print(f"{Color.RED}  ✗ Unexpected error: {e}{Color.RESET}")

def main():
    """Entry point."""
    calc_ui = CalculatorUI()
    calc_ui.run()

if __name__ == "__main__":
    main()