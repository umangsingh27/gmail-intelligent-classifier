import sys
import os
import warnings

# Suppress all warnings (System, FuturWarnings, etc.)
warnings.filterwarnings("ignore")

# Ensure the project root is in the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from src.main import Application
except ImportError as e:
    print(f"Error importing application: {e}")
    print("Please ensure you are running this script from the project root.")
    sys.exit(1)

if __name__ == "__main__":
    print("Initializing Gmail Classification System...")
    try:
        app = Application()
        app.start()
    except KeyboardInterrupt:
        print("\nShutdown requested. Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal Error: {e}")
        sys.exit(1)
