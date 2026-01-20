"""Lowkey - Node-Based Voice Processor - Main Entry Point"""
from src.ui.app import LowkeyApp


def main():
    """Main entry point for the application"""
    print("Starting Lowkey - Node-Based Voice Processor...")
    
    app = LowkeyApp()
    app.setup()
    app.run()
    
    print("Lowkey closed.")


if __name__ == "__main__":
    main()
