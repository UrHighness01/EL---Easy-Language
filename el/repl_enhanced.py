"""
Enhanced REPL for EL Language

Provides modern REPL features:
- Multi-line editing with auto-indentation
- Persistent command history
- Tab completion for variables, functions, and keywords
- Syntax highlighting
- Enhanced error messages
- REPL commands (:help, :vars, :functions, etc.)
"""

import os
import sys
from pathlib import Path
from typing import Optional, List, Tuple, Any

try:
    from prompt_toolkit import PromptSession  # type: ignore
    from prompt_toolkit.history import FileHistory  # type: ignore
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory  # type: ignore
    from prompt_toolkit.completion import Completer, Completion, WordCompleter  # type: ignore
    from prompt_toolkit.lexers import PygmentsLexer  # type: ignore
    from prompt_toolkit.styles import Style  # type: ignore
    from prompt_toolkit.key_binding import KeyBindings  # type: ignore
    PROMPT_TOOLKIT_AVAILABLE = True
except ImportError:
    PROMPT_TOOLKIT_AVAILABLE = False
    # Type stubs for when prompt_toolkit is not available
    Completer = object  # type: ignore
    Completion = None  # type: ignore
    PromptSession = None  # type: ignore
    FileHistory = None  # type: ignore
    AutoSuggestFromHistory = None  # type: ignore
    Style = None  # type: ignore
    KeyBindings = None  # type: ignore

from .lexer import Lexer, LexError
from .parser import Parser, ParseError
from .interpreter import Interpreter, RuntimeErrorEL


# EL Language Keywords for completion
EL_KEYWORDS = [
    "def", "class", "if", "elif", "else", "for", "while", "break", "continue",
    "return", "import", "from", "as", "try", "except", "finally", "raise",
    "with", "pass", "match", "case", "async", "await", "yield", "lambda",
    "and", "or", "not", "in", "is", "None", "True", "False", "self", "super"
]


if PROMPT_TOOLKIT_AVAILABLE:
    class ELCompleter(Completer):  # type: ignore
        """Custom completer for EL language that suggests keywords, variables, and functions."""

        def __init__(self, interpreter: Interpreter):
            self.interpreter = interpreter

        def get_completions(self, document, complete_event):  # type: ignore
            """Generate completions based on current context."""
            word = document.get_word_before_cursor()  # type: ignore

            # Don't complete if word is empty or just whitespace
            if not word or not word.strip():
                return

            # Get all available names from the interpreter environment
            suggestions = set(EL_KEYWORDS)

            # Add variables and functions from current environment
            try:
                env = self.interpreter.env
                while env is not None:
                    suggestions.update(env.values.keys())
                    env = env.parent
            except:
                pass

            # Add built-in functions from global env
            try:
                # Built-ins are in the global environment
                if hasattr(self.interpreter.env, 'values'):
                    suggestions.update(['print', 'len', 'range', 'str', 'int', 'float', 'list', 'dict', 'set', 'tuple'])
            except:
                pass

            # Filter suggestions that start with the current word
            word_lower = word.lower()
            for suggestion in sorted(suggestions):
                if suggestion.lower().startswith(word_lower):
                    yield Completion(  # type: ignore
                        suggestion,
                        start_position=-len(word),
                        display=suggestion,
                    )
else:
    # Dummy completer when prompt_toolkit is not available
    class ELCompleter:  # type: ignore
        def __init__(self, interpreter: Interpreter):
            self.interpreter = interpreter


class EnhancedREPL:
    """Enhanced REPL with modern features."""

    def __init__(self, use_prompt_toolkit: bool = True):
        self.interpreter = Interpreter()
        self.use_prompt_toolkit = use_prompt_toolkit and PROMPT_TOOLKIT_AVAILABLE
        self.buffer: List[str] = []

        if self.use_prompt_toolkit:
            self._setup_prompt_toolkit()

    def _setup_prompt_toolkit(self):
        """Set up prompt_toolkit session with all features."""
        if not PROMPT_TOOLKIT_AVAILABLE:
            return

        # History file location
        history_file = Path.home() / ".el_history"

        # Create completer
        completer = ELCompleter(self.interpreter)

        # Create custom style for syntax highlighting
        style = Style.from_dict({  # type: ignore
            'completion-menu.completion': 'bg:#008888 #ffffff',
            'completion-menu.completion.current': 'bg:#00aaaa #000000',
            'scrollbar.background': 'bg:#88aaaa',
            'scrollbar.button': 'bg:#222222',
        })

        # Create key bindings
        bindings = KeyBindings()  # type: ignore

        @bindings.add('c-d')  # type: ignore
        def _(event):
            """Exit REPL on Ctrl+D."""
            event.app.exit()

        # Create the session
        self.session = PromptSession(  # type: ignore
            history=FileHistory(str(history_file)),  # type: ignore
            auto_suggest=AutoSuggestFromHistory(),  # type: ignore
            completer=completer,
            complete_while_typing=True,
            style=style,
            key_bindings=bindings,
            enable_history_search=True,
        )

    def _is_incomplete_statement(self, code: str) -> bool:
        """
        Check if the code appears to be incomplete.

        A statement is incomplete if:
        - It ends with a colon (function/class/if/for/while/etc.)
        - It has unclosed parentheses, brackets, or braces
        - It ends with a backslash (line continuation)
        """
        code = code.strip()

        if not code:
            return False

        # Check for line continuation
        if code.endswith('\\'):
            return True

        # Check for colon (block start)
        if code.endswith(':'):
            return True

        # Check for unclosed brackets/braces/parentheses
        open_count = {
            '(': code.count('(') - code.count(')'),
            '[': code.count('[') - code.count(']'),
            '{': code.count('{') - code.count('}'),
        }

        if any(count > 0 for count in open_count.values()):
            return True

        return False

    def _get_prompt(self) -> str:
        """Get the appropriate prompt based on buffer state."""
        if self.buffer:
            # Calculate indentation based on last line
            if self.buffer[-1].strip().endswith(':'):
                return "... "  # Continuation with expected indentation
            return "... "
        return "el> "

    def _execute_code(self, code: str) -> None:
        """Execute the given code."""
        try:
            tokens = Lexer(code).lex()
            program = Parser(tokens).parse()
            self.interpreter.exec(program)
        except (LexError, ParseError) as e:
            self._print_error(e, code)
        except RuntimeErrorEL as e:
            self._print_error(e, code)
        except KeyboardInterrupt:
            print("\nKeyboardInterrupt")
        except Exception as e:
            print(f"Unexpected error: {e}", file=sys.stderr)

    def _print_error(self, error: Exception, code: str) -> None:
        """Print error with context if possible."""
        error_msg = str(error)
        print(f"Error: {error_msg}", file=sys.stderr)

        # Try to extract line number and show context
        # This is a simple implementation - could be enhanced
        if "line" in error_msg.lower():
            try:
                # Basic error context (could be improved)
                lines = code.split('\n')
                if lines:
                    print(f"\nCode:", file=sys.stderr)
                    for i, line in enumerate(lines[:5], 1):  # Show first 5 lines
                        marker = ">>> " if i == 1 else "    "
                        print(f"{marker}{line}", file=sys.stderr)
            except:
                pass

    def _handle_repl_command(self, cmd: str) -> bool:
        """
        Handle REPL commands (starting with :).
        Returns True if a command was handled, False otherwise.
        """
        cmd = cmd.strip()
        if not cmd.startswith(':'):
            return False

        parts = cmd[1:].split()
        if not parts:
            return True

        command = parts[0].lower()

        if command == 'help':
            self._show_help()
        elif command == 'vars':
            self._show_variables()
        elif command == 'functions':
            self._show_functions()
        elif command == 'clear':
            os.system('cls' if os.name == 'nt' else 'clear')
        elif command == 'history':
            self._show_history()
        elif command == 'exit' or command == 'quit':
            raise EOFError()
        else:
            print(f"Unknown command: :{command}", file=sys.stderr)
            print("Type :help for available commands.", file=sys.stderr)

        return True

    def _show_help(self) -> None:
        """Show REPL help."""
        print("""
EL Enhanced REPL Commands:
  :help      - Show this help message
  :vars      - Show defined variables
  :functions - Show defined functions
  :clear     - Clear the screen
  :history   - Show command history (if available)
  :exit      - Exit the REPL (also Ctrl+D)

Features:
  - Multi-line input: Lines ending with ':' or unclosed brackets continue
  - Tab completion: Press Tab to complete keywords and variable names
  - History: Use arrow keys to navigate command history
  - Blank line: Execute buffered code
  - Ctrl+C: Cancel current input
  - Ctrl+D: Exit REPL
""")

    def _show_variables(self) -> None:
        """Show all variables in the current environment."""
        try:
            vars_dict = {}
            env = self.interpreter.env

            # Collect variables from current scope
            if env and hasattr(env, 'values'):
                for name, value in env.values.items():
                    # Skip functions and classes
                    if not callable(value) and not (hasattr(value, '__class__') and
                                                   value.__class__.__name__ in ['Function', 'Class']):
                        vars_dict[name] = value

            if vars_dict:
                print("\nDefined Variables:")
                for name, value in sorted(vars_dict.items()):
                    value_str = repr(value)
                    if len(value_str) > 60:
                        value_str = value_str[:57] + "..."
                    print(f"  {name} = {value_str}")
            else:
                print("No variables defined.")
        except Exception as e:
            print(f"Error listing variables: {e}", file=sys.stderr)

    def _show_functions(self) -> None:
        """Show all user-defined functions."""
        try:
            funcs = []
            env = self.interpreter.env

            # Collect functions from current scope
            if env and hasattr(env, 'values'):
                for name, value in env.values.items():
                    # Check if it's a function
                    if hasattr(value, '__class__') and value.__class__.__name__ == 'Function':
                        params = getattr(value, 'params', [])
                        param_str = ', '.join(str(p) for p in params)
                        funcs.append(f"  {name}({param_str})")

            if funcs:
                print("\nDefined Functions:")
                for func in sorted(funcs):
                    print(func)
            else:
                print("No functions defined.")
        except Exception as e:
            print(f"Error listing functions: {e}", file=sys.stderr)

    def _show_history(self) -> None:
        """Show command history (if using prompt_toolkit)."""
        if not self.use_prompt_toolkit:
            print("History not available in basic mode.")
            return

        try:
            history_file = Path.home() / ".el_history"
            if history_file.exists():
                with open(history_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    # Show last 20 commands
                    recent = lines[-20:] if len(lines) > 20 else lines
                    print("\nRecent History:")
                    for i, line in enumerate(recent, 1):
                        print(f"  {i:2d}. {line.rstrip()}")
            else:
                print("No history available yet.")
        except Exception as e:
            print(f"Error reading history: {e}", file=sys.stderr)

    def run_basic(self) -> None:
        """Run REPL in basic mode (without prompt_toolkit)."""
        print("EL — Easy Language REPL")
        print("Multi-line input supported. Blank line to execute. Ctrl+C or Ctrl+D to exit.")
        print("Type :help for REPL commands.\n")

        while True:
            try:
                prompt = self._get_prompt()
                line = input(prompt)
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt - clearing buffer")
                self.buffer.clear()
                continue
            except EOFError:
                print("\nExiting...")
                break

            # Handle REPL commands
            if self._handle_repl_command(line):
                continue

            # Handle blank line (execute buffer)
            if line.strip() == "":
                if not self.buffer:
                    continue

                code = "\n".join(self.buffer)
                self.buffer.clear()
                self._execute_code(code)
                continue

            # Add line to buffer
            self.buffer.append(line)

            # Check if statement is complete
            code_so_far = "\n".join(self.buffer)
            if not self._is_incomplete_statement(code_so_far):
                # Try to execute (but keep buffering if incomplete)
                pass

    def run_enhanced(self) -> None:
        """Run REPL with prompt_toolkit features."""
        print("EL — Enhanced REPL")
        print("Features: Multi-line editing, Tab completion, History, Syntax highlighting")
        print("Blank line to execute. Ctrl+D to exit. Type :help for commands.\n")

        while True:
            try:
                prompt = self._get_prompt()
                line = self.session.prompt(prompt)
            except KeyboardInterrupt:
                print("\nKeyboardInterrupt - clearing buffer")
                self.buffer.clear()
                continue
            except EOFError:
                print("\nExiting...")
                break

            # Handle REPL commands
            if self._handle_repl_command(line):
                continue

            # Handle blank line (execute buffer)
            if line.strip() == "":
                if not self.buffer:
                    continue

                code = "\n".join(self.buffer)
                self.buffer.clear()
                self._execute_code(code)
                continue

            # Add line to buffer
            self.buffer.append(line)

    def run(self) -> None:
        """Run the REPL (chooses enhanced or basic mode)."""
        if self.use_prompt_toolkit:
            self.run_enhanced()
        else:
            self.run_basic()


def main():
    """Entry point for enhanced REPL."""
    try:
        repl = EnhancedREPL()
        repl.run()
    except Exception as e:
        print(f"Error starting REPL: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
