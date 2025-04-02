from flask import Flask, jsonify, request
import subprocess
import psutil
import time
import threading
import os
import json

app = Flask(__name__)

# Constants for file-based communication
COMMAND_FILE = "record_commands.json"
STATUS_FILE = "record_status.json"

# Global variables for process management and timer
main_app_process = None
verify_process = None
recording_process = None
restart_process = None
timer_start_time = None
is_timer_running = False
restart_opened = False

def start_main_app():
    """Function to automatically run mainApp.py when the API starts."""
    global main_app_process
    try:
        # Check if mainApp.py is already running
        for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
            if proc.info['cmdline'] and 'mainApp.py' in proc.info['cmdline']:
                print("mainApp.py is already running.")
                return  # Exit if it's already running

        print("Starting mainApp.py...")
        # Run mainApp.py
        main_app_process = subprocess.Popen(["python", "mainApp.py"])
        print("mainApp.py started.")

    except Exception as e:
        print(f"❌ Error running mainApp.py: {e}")

def verify_user(name):
    """Start the recording process."""
    global verify_process
    try:
        # prints the of the recording user
        print(f"Recording started for {name}.")
    except Exception as e:
        print(f"❌ {e} not found")

def get_time():
    """Get the current time of the timer."""
    if is_timer_running:
        elapsed_time = time.time() - timer_start_time
        return elapsed_time
    return 0

def start_timer(name):
    """Start the timer and initiate the recording."""
    global timer_start_time, is_timer_running, recording_process, restart_opened
    
    # Reset restart flag
    restart_opened = False
    
    # Clean up any existing status/command files
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)
        
    try:
        # Start record.py and pass name
        recording_process = subprocess.Popen(["python", "record.py", name])
        print(f"✅ Started recording for {name}")
    except Exception as e:
        print(f"❌ Error starting record.py: {e}") 

    if not is_timer_running:
        timer_start_time = time.time()  # Store the start time of the timer
        is_timer_running = True
        print("Timer started.")

def send_command(command, data=None):
    """Send a command to record.py via file"""
    if data is None:
        data = {}
    
    data["command"] = command
    data["timestamp"] = time.time()
    
    try:
        with open(COMMAND_FILE, 'w') as f:
            json.dump(data, f)
        return True
    except IOError as e:
        print(f"❌ Error writing command file: {e}")
        return False

def check_status():
    """Check the status file from record.py"""
    if not os.path.exists(STATUS_FILE):
        return None
    
    try:
        with open(STATUS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"❌ Error reading status file: {e}")
        return None

def open_restart():
    """Safely open restart.py and notify record.py"""
    global restart_process, restart_opened
    
    if restart_opened:
        print("⚠️ Restart.py already opened")
        return
    
    print("Opening Restart.py...")
    restart_process = subprocess.Popen(["python", "restart.py"])
    restart_opened = True
    
    # Notify record.py that restart has been opened
    send_command("restart_opened")
    print("✅ Opened restart.py and notified record.py")

def stop_timer():
    """Stop the timer by sending command to record.py."""
    global timer_start_time, is_timer_running, recording_process

    if is_timer_running:
        try:
            # Send a stop command to record.py
            if send_command("stop"):
                print("Successfully sent stop command to record.py")
            else:
                print("Failed to send stop command")
                
            # Wait briefly for the process to save and exit
            max_wait = 10  # Maximum seconds to wait
            for _ in range(max_wait):
                # Check if process has exited
                if recording_process and recording_process.poll() is not None:
                    break
                
                # Check status file
                status_data = check_status()
                if status_data and status_data.get("status") in ["saved", "closed"]:
                    break
                    
                time.sleep(1)
            
            # If process is still running, force terminate it
            if recording_process and recording_process.poll() is None:
                print("Recording process still running. Terminating...")
                recording_process.terminate()
                try:
                    recording_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    recording_process.kill()
                    recording_process.wait()
        except Exception as e:
            print(f"❌ Error stopping recording: {e}")
            # Fallback to forceful termination
            if recording_process and recording_process.poll() is None:
                print("Forcefully terminating recording process...")
                recording_process.terminate()
                try:
                    recording_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    recording_process.kill()
                    recording_process.wait()
        
        print("Recording stopped.")
        recording_process = None
        
        # Reset timer state
        elapsed_time = time.time() - timer_start_time if timer_start_time else 0
        print(f"Timer stopped. Elapsed time: {elapsed_time} seconds.")
        timer_start_time = None
        is_timer_running = False
    else:
        print("No timer running.")

def reset_timer():
    """reset the timer"""
    global restart_process, restart_opened

    # First stop any existing recording
    stop_timer()
    
    # Then handle restart.py if it's running
    if restart_process and restart_process.poll() is None:
        print("Terminating restart.py...")
        restart_process.terminate()
        restart_process.wait()  # Wait for the process to terminate
        restart_process = None
        restart_opened = False
        print("Restart.py terminated.")
    else:
        print("No restart process running.")

# Background thread to monitor status file
def status_monitor():
    last_status = None
    
    while True:
        if os.path.exists(STATUS_FILE):
            status_data = check_status()
            
            if status_data and status_data != last_status:
                status = status_data.get("status")
                name = status_data.get("name", "Unknown")
                restart_already_opened = status_data.get("restart_opened", False)
                
                print(f"Status update from record.py: {status} for {name}")
                
                if status == "completed" or status == "closed" or status == "saved":
                    global is_timer_running, timer_start_time, restart_opened
                    
                    # Only reset timer state if it's still running
                    if is_timer_running:
                        is_timer_running = False
                        timer_start_time = None
                    
                    # Open restart.py if we detect the recording has finished
                    # AND restart.py hasn't been opened yet
                    if (not restart_opened and not restart_already_opened and 
                        (recording_process is None or recording_process.poll() is not None)):
                        open_restart()
                
                last_status = status_data
        
        time.sleep(1)  # Check every second

@app.route('/verify', methods=['POST'])
def user_endpoint():
    """Start recording and switch to recording mode."""
    data = request.json
    name = data.get("name", "Unknown User")  # Default if no name is provided

    # Start recording and switch from mainApp.py
    verify_user(name)

    global main_app_process
    if main_app_process:
        print("Terminating mainApp.py...")
        main_app_process.terminate()  # Terminate mainApp.py
        main_app_process.wait()  # Wait for the process to terminate

    return jsonify({"status": "received", "name": name})

@app.route('/syncTimer', methods=['GET'])
def sync_timer_endpoint():
    current_time = get_time()
    return jsonify({"time": current_time, "is_running": is_timer_running}), 200

@app.route('/startTimer', methods=['POST'])
def start_timer_endpoint():
    """Start the timer and initiate the recording."""
    data = request.json
    name = data.get("name", "Unknown User")  # Default if no name is provided

    # Start the timer and record.py with the provided name
    start_timer(name)

    return jsonify({"status": "Recording started successfully"}), 200

@app.route('/stopTimer', methods=['POST'])
def stop_timer_endpoint():
    """Stop recording and opens restart.py."""
    global restart_opened
    
    # Stop the recording
    stop_timer()

    # Open Restart.py if it hasn't been opened yet
    if not restart_opened:
        open_restart()

    return jsonify({"status": "Recording stopped and saved successfully, Opened Restart"}), 200

@app.route('/resetTimer', methods=['POST'])
def reset_timer_endpoint():
    """Reopens the record.py or Disconnect"""
    global recording_process, main_app_process, restart_opened
    reset_timer()

    #Open Record.py
    if recording_process is None:
        print("Reopening record.py")
        # Get data from the current request
        data = request.json
        name = data.get("name", "Unknown User")
        
        # Reset restart flag
        restart_opened = False
        
        # Call start_timer directly instead of the endpoint
        start_timer(name)
        return jsonify({"status": "Recording started successfully"}), 200
  
    #Returns to MainApp
    else:
        return logout_endpoint()

@app.route('/logout', methods=['POST'])
def logout_endpoint():
    """Reset timer and return to mainApp."""
    global main_app_process, restart_opened

    print("➡️ Logout request received")  # Debugging log

    try:
        stop_timer()
        
        # Reset restart flag
        restart_opened = False

        # Restart mainApp.py safely
        if main_app_process is None or main_app_process.poll() is not None:
            print("✅ Starting mainApp.py...")
            main_app_process = subprocess.Popen(["python", "mainApp.py"])
        else:
            print("⚠️ mainApp.py is already running.")

        return jsonify({"status": "Logged out successfully"}), 200

    except Exception as e:
        print(f"❌ Error during logout: {e}")  # Print error
        return jsonify({"error": str(e)}), 500  # Send error response

if __name__ == '__main__':
    # Clean up any existing status files
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)
    
    # Start the main app and status monitor in separate threads
    threading.Thread(target=start_main_app, daemon=True).start()
    threading.Thread(target=status_monitor, daemon=True).start()

    app.run(host='0.0.0.0', port=5000, debug=True)