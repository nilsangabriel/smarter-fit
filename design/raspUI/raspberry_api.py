#reaspberry_api.py
from flask import Flask, jsonify, request
import subprocess
import psutil
import time
import threading

app = Flask(__name__)

# Global variables for process management and timer
main_app_process = None
recording_process = None
timer_start_time = None
is_timer_running = False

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

def start_recording(name):
    """Start the recording process."""
    global recording_process
    try:
        # Start record.py and pass name
        recording_process = subprocess.Popen(["python", "record.py", name])
        print(f"Recording started for {name}.")
    except Exception as e:
        print(f"❌ Error starting record.py: {e}")

def start_timer():
    """Start the timer."""
    global timer_start_time, is_timer_running
    if not is_timer_running:
        timer_start_time = time.time()  # Store the start time of the timer
        is_timer_running = True
        print("Timer started.")

def stop_timer():
    """Stop the timer."""
    global timer_start_time, is_timer_running
    if is_timer_running:
        elapsed_time = time.time() - timer_start_time if timer_start_time else 0
        print(f"Timer stopped. Elapsed time: {elapsed_time} seconds.")
        timer_start_time = None
        is_timer_running = False

def get_time():
    """Get the current time of the timer."""
    if is_timer_running:
        elapsed_time = time.time() - timer_start_time
        return elapsed_time
    return 0

def stop_recording():
    """Stop the recording process."""
    global recording_process
    if recording_process:
        print("Terminating recording...")
        recording_process.terminate()
        recording_process.wait()  # Wait for the process to terminate
        print("Recording stopped.")
        recording_process = None
    else:
        print("No recording process running.")

def close_main_app():
    """Stop the recording process."""
    global main_app_process
    if main_app_process:
        print("Terminating recording...")
        main_app_process.terminate()
        main_app_process.wait()  # Wait for the process to terminate
        print("Main App close.")
        main_app_process = None
    else:
        print("No MainApp process running.")

@app.route('/startRecording', methods=['POST'])
def start_recording_endpoint():
    """Start recording and switch to recording mode."""
    data = request.json
    name = data.get("name", "Unknown User")  # Default if no name is provided

    # Start recording and switch from mainApp.py
    start_recording(name)

    global main_app_process
    if main_app_process:
        print("Terminating mainApp.py...")
        main_app_process.terminate()  # Terminate mainApp.py
        main_app_process.wait()  # Wait for the process to terminate

    return jsonify({"status": "Recording started", "name": name})

@app.route('/stopRecording', methods=['POST'])
def stop_recording_endpoint():
    """Stop recording and switch back to mainApp.py."""
    global main_app_process
    stop_recording()  # Stop recording

    # Restart mainApp.py
    if main_app_process is None or main_app_process.poll() is not None:
        print("Starting mainApp.py...")
        main_app_process = subprocess.Popen(["python", "mainApp.py"])

    return jsonify({"status": "Recording stopped, returned to mainApp"})

@app.route('/startTimer', methods=['POST'])
def start_timer_endpoint():
    """Start the timer."""
    start_timer()
    return jsonify({"status": "Timer started successfully"}), 200

@app.route('/stopTimer', methods=['POST'])
def stop_timer_endpoint():
    """Stop the timer."""
    stop_timer()
    return jsonify({"status": "Timer stopped successfully"}), 200

@app.route('/syncTimer', methods=['GET'])
def sync_timer_endpoint():
    current_time = get_time()
    return jsonify({"time": current_time, "is_running": is_timer_running}), 200

@app.route('/logout', methods=['POST'])
def logout_endpoint():
    """Reset timer and return to mainApp."""
    global main_app_process  

    print("➡️ Logout request received")  # Debugging log

    try:
        stop_timer()
        stop_recording()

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
    # Start the main app in a separate thread so it runs in parallel with the API server
    threading.Thread(target=start_main_app, daemon=True).start()

    app.run(host='0.0.0.0', port=5000, debug=True)
