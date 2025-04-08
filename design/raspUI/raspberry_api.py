#raspberry_api.py
import cloudinary
import cloudinary.uploader
import cloudinary.api
import uuid
from flask import Flask, jsonify, request
import subprocess
import psutil
import time
import threading
import os
import json
import requests
import glob
from dotenv import load_dotenv

load_dotenv()

cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET')
)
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
restart_lock = threading.Lock()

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

def verify_user(name, uid):
    """Start the recording process."""
    global verify_process
    try:
        # Ensure uid is never None or empty
        if not uid:
            print("⚠️ WARNING: Empty UID received in verify_user!")
            uid = "unknown_user"  # Set a default but distinctive value
            
        # Store user info in status file for later retrieval
        status_data = {
            "status": "verified",
            "name": name,
            "uid": uid,  # Store the UID in the status file
            "timestamp": time.time(),
            "restart_opened": False
        }
        
        # Create command file as well with the UID for redundancy
        command_data = {
            "command": "verify",
            "name": name,
            "uid": uid,
            "timestamp": time.time()
        }
        
        try:
            with open(STATUS_FILE, 'w') as f:
                json.dump(status_data, f)
            with open(COMMAND_FILE, 'w') as f:
                json.dump(command_data, f)
            print(f"✅ Stored user info for {name} with uid {uid}.")
        except IOError as e:
            print(f"❌ Error writing user info: {e}")
            
    except Exception as e:
        print(f"❌ Error in verify_user: {e}")

def get_time():
    """Get the current time of the timer."""
    if is_timer_running:
        elapsed_time = time.time() - timer_start_time
        return elapsed_time
    return 0

def start_timer(name, uid=None):
    """Start the timer and initiate the recording. Now with proper UID handling."""
    global timer_start_time, is_timer_running, recording_process, restart_opened, main_app_process
    
    # Make sure we properly terminate mainApp.py if it's running
    if main_app_process and main_app_process.poll() is None:
        print("Terminating mainApp.py...")
        try:
            main_app_process.terminate()  # Terminate mainApp.py
            main_app_process.wait(timeout=5)  # Wait with timeout
        except (subprocess.TimeoutExpired, Exception) as e:
            print(f"Error terminating mainApp.py: {e}")
            try:
                main_app_process.kill()  # Force kill if timeout
                main_app_process.wait()
            except Exception as e:
                print(f"Error force killing mainApp.py: {e}")
        main_app_process = None
        print("mainApp.py terminated.")
    
    # Reset restart flag with lock
    with restart_lock:
        restart_opened = False
    
    # Rest of your existing start_timer code remains unchanged
    # ...
    
    # Validate and preserve the UID - critical fix
    if not uid or uid == "unknown":
        print("⚠️ WARNING: Missing/unknown UID in start_timer, checking for previous value")
        # Try to get UID from existing status file first
        previous_uid = None
        if os.path.exists(STATUS_FILE):
            try:
                with open(STATUS_FILE, 'r') as f:
                    previous_status = json.load(f)
                    if "uid" in previous_status and previous_status["uid"] != "unknown":
                        previous_uid = previous_status["uid"]
                        print(f"Retrieved previous UID from status: {previous_uid}")
            except Exception as e:
                print(f"❌ Error reading previous status: {e}")
                
        # If not found in status, check command file
        if not previous_uid and os.path.exists(COMMAND_FILE):
            try:
                with open(COMMAND_FILE, 'r') as f:
                    command_data = json.load(f)
                    if "uid" in command_data and command_data["uid"] != "unknown":
                        previous_uid = command_data["uid"]
                        print(f"Retrieved previous UID from command: {previous_uid}")
            except Exception as e:
                print(f"❌ Error reading command file: {e}")
                
        # Use the retrieved UID if found
        if previous_uid:
            uid = previous_uid
        else:
            print("⚠️ No previous UID found, this will cause issues with video upload!")
    
    # Backup existing files before removal
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r') as f:
                old_status = json.load(f)
            with open("status_backup.json", 'w') as f:
                json.dump(old_status, f)
            print("✅ Backed up previous status")
        except Exception as e:
            print(f"❌ Error backing up status: {e}")
    
    # Clean up any existing status/command files
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)
        
    try:
        # Create command file with UID before starting record.py
        command_data = {
            "command": "start",
            "name": name,
            "uid": uid,
            "timestamp": time.time()
        }
        with open(COMMAND_FILE, 'w') as f:
            json.dump(command_data, f)
        print(f"✅ Created command file with UID: {uid}")
        
        # Start record.py and pass name and uid
        recording_process = subprocess.Popen(["python", "record.py", name, uid if uid else "unknown"])
        print(f"✅ Started recording for {name} with UID: {uid}")
        
        # Save the status with the correct UID
        status_data = {
            "status": "started",
            "name": name,
            "uid": uid,  # Store the verified UID
            "message": "Recording started",
            "timestamp": time.time(),
            "restart_opened": False
        }
        
        try:
            with open(STATUS_FILE, 'w') as f:
                json.dump(status_data, f)
            print(f"✅ Created status file with UID: {uid}")
        except IOError as e:
            print(f"Error writing status: {e}")
            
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

def is_process_running(process_name):
    """Check if a process with the given name is running."""
    try:
        for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
            try:
                if proc.info['cmdline'] and any(process_name in cmd for cmd in proc.info['cmdline']):
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return False
    except Exception as e:
        print(f"Error checking process: {e}")
        return False  # Safer to return False on error

def open_restart():
    """Safely open restart.py and notify record.py"""
    global restart_process, restart_opened
    
    # Use a lock to prevent race conditions
    with restart_lock:
        # First check if restart is already opened according to our flag
        if restart_opened:
            print("⚠️ Restart.py already opened according to flag")
            return
            
        # Then check if restart.py is already running using our process checker
        if is_process_running('restart.py'):
            print("⚠️ Restart.py is already running according to process check")
            restart_opened = True  # Update our flag to match reality
            return
        
        # Only if both checks pass, open restart.py
        try:
            print("Opening Restart.py...")
            restart_process = subprocess.Popen(["python", "restart.py"])
            restart_opened = True
            
            # Notify record.py that restart has been opened
            send_command("restart_opened")
            print("✅ Opened restart.py and notified record.py")
        except Exception as e:
            print(f"❌ Error opening restart.py: {e}")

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
            video_saved = False
            video_filename = None
            
            for _ in range(max_wait):
                # Check if process has exited
                if recording_process and recording_process.poll() is not None:
                    break
                
                # Check status file
                status_data = check_status()
                if status_data and status_data.get("status") == "saved":
                    video_saved = True
                    # Try to extract the filename
                    message = status_data.get("message", "")
                    if "Video saved as" in message:
                        video_filename = message.split("Video saved as ")[1].strip()
                    break
                elif status_data and status_data.get("status") == "closed":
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
            
            # THIS IS THE ONLY PLACE VIDEO UPLOADS SHOULD HAPPEN
            print("Attempting to find and upload the saved video...")
            
            # Try to get the filename from status first
            if not video_filename:
                # Try to find the most recent .avi file
                video_files = glob.glob("*.avi")
                if video_files:
                    # Sort by creation time, newest first
                    video_filename = sorted(video_files, key=os.path.getctime, reverse=True)[0]
                    print(f"Found most recent video file: {video_filename}")
            
            # If we have a filename, try to upload it
            if video_filename:
                print(f"Video found, attempting to upload: {video_filename}")
                upload_result = upload_video(video_filename)
                if upload_result.get("status") == "success":
                    print("Video uploaded successfully!")
                else:
                    print(f"Failed to upload video: {upload_result.get('message')}")
            else:
                print("No video file found to upload.")
                    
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

    # First, try to get the current UID before stopping
    current_uid = None
    status_data = check_status()
    if status_data and "uid" in status_data:
        current_uid = status_data.get("uid")
        print(f"Preserved UID before reset: {current_uid}")

    # Stop any existing recording
    stop_timer()
    
    # Then handle restart.py if it's running
    with restart_lock:  # Add lock when modifying shared flag
        if restart_process and restart_process.poll() is None:
            print("Terminating restart.py...")
            try:
                restart_process.terminate()
                restart_process.wait(timeout=5)  # Add timeout
            except (subprocess.TimeoutExpired, Exception) as e:
                print(f"Error terminating restart.py: {e}")
                try:
                    restart_process.kill()  # Force kill if timeout
                    restart_process.wait()
                except Exception as e2:
                    print(f"Error force killing restart.py: {e2}")
            restart_process = None
            restart_opened = False
            print("Restart.py terminated.")
        else:
            print("No restart process running.")
            
        # Also check for and kill any other restart.py instances
        for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
            try:
                if proc.info['cmdline'] and any('restart.py' in cmd for cmd in proc.info['cmdline']):
                    print(f"Found additional restart.py process (PID: {proc.info['pid']}). Terminating...")
                    psutil.Process(proc.info['pid']).terminate()
            except Exception as e:
                print(f"Error terminating extra restart.py process: {e}")
                
        # Make sure the flag is reset even if process is not found
        restart_opened = False
        
    # Create a temporary status file with the preserved UID
    if current_uid:
        try:
            temp_status = {
                "status": "reset",
                "uid": current_uid,
                "timestamp": time.time()
            }
            with open(STATUS_FILE, 'w') as f:
                json.dump(temp_status, f)
        except Exception as e:
            print(f"❌ Error preserving UID: {e}")

def status_monitor():
    last_status = None
    
    while True:
        if os.path.exists(STATUS_FILE):
            try:
                status_data = check_status()
                
                if status_data and status_data != last_status:
                    status = status_data.get("status")
                    name = status_data.get("name", "Unknown")
                    restart_already_opened = status_data.get("restart_opened", False)
                    
                    print(f"Status update from record.py: {status} for {name}")
                    
                    if status == "completed" or status == "closed" or status == "saved":
                        global is_timer_running, timer_start_time
                        
                        # Only reset timer state if it's still running
                        if is_timer_running:
                            is_timer_running = False
                            timer_start_time = None
                        
                        # Use the lock when checking/changing restart_opened flag
                        with restart_lock:
                            # Improved check to prevent multiple restart windows
                            should_open_restart = (
                                not restart_opened and 
                                not restart_already_opened and 
                                not is_process_running('restart.py') and
                                (recording_process is None or recording_process.poll() is not None)
                            )
                        
                        if should_open_restart:
                            open_restart()
                    
                    last_status = status_data
            except Exception as e:
                print(f"Error in status monitor: {e}")
        
        time.sleep(1)  # Check every second

def upload_video(video_filename=None):
    """
    Uploads the most recently recorded video directly to Cloudinary,
    then notifies the main server about the uploaded video URL.
    
    Returns:
        dict: Response from the server or error information
    """
    SERVER_URL = "https://pd20.onrender.com/uploadVideo"
    
    try:
        # Get the video filename (same logic as before)
        if video_filename is None:
            status_data = check_status()
            if status_data and "message" in status_data:
                message = status_data.get("message", "")
                if "Video saved as" in message:
                    video_filename = message.split("Video saved as ")[1].strip()
                    print(f"Found video filename from status: {video_filename}")
        
        # If still no filename, find the most recent .avi file
        if video_filename is None or not os.path.exists(video_filename):
            video_files = glob.glob("*.avi")
            if video_files:
                video_filename = sorted(video_files, key=os.path.getctime, reverse=True)[0]
                print(f"Using most recent video file: {video_filename}")
            else:
                return {"status": "error", "message": "No video files found"}
        
        if not os.path.exists(video_filename):
            return {"status": "error", "message": f"Video file not found: {video_filename}"}
        
        # Get user_uid with the improved approach (same as before)
        user_uid = None
        
        # Check backup status file first
        if os.path.exists("status_backup.json"):
            try:
                with open("status_backup.json", 'r') as f:
                    backup_data = json.load(f)
                    if "uid" in backup_data and backup_data["uid"] != "unknown":
                        user_uid = backup_data["uid"]
                        print(f"Retrieved UID from status backup: {user_uid}")
            except Exception as e:
                print(f"Failed to read backup status: {e}")
        
        # Then check current status file
        if not user_uid or user_uid == "unknown":
            status_data = check_status()
            if status_data and "uid" in status_data and status_data["uid"] != "unknown":
                user_uid = status_data["uid"]
                print(f"Retrieved UID from status file: {user_uid}")
        
        # Try command file as fallback
        if not user_uid or user_uid == "unknown":
            try:
                if os.path.exists(COMMAND_FILE):
                    with open(COMMAND_FILE, 'r') as f:
                        cmd_data = json.load(f)
                        if "uid" in cmd_data and cmd_data["uid"] != "unknown":
                            user_uid = cmd_data["uid"]
                            print(f"Retrieved UID from command file: {user_uid}")
            except Exception as e:
                print(f"Failed to get UID from command file: {e}")
        
        # Check if we have an extra backup file
        if (not user_uid or user_uid == "unknown") and os.path.exists("uid_backup.txt"):
            try:
                with open("uid_backup.txt", 'r') as f:
                    saved_uid = f.read().strip()
                    if saved_uid and saved_uid != "unknown":
                        user_uid = saved_uid
                        print(f"Retrieved UID from dedicated backup file: {user_uid}")
            except Exception as e:
                print(f"Failed to read UID backup file: {e}")
        
        # If still no UID, use a placeholder but log a warning
        if not user_uid or user_uid == "unknown":
            print("⚠️ ERROR: Failed to get valid UID from any source!")
            return {"status": "error", "message": "Cannot upload video without valid UID"}
        
        # Extract the original filename and username 
        originalFileName = os.path.basename(video_filename)
        username = originalFileName.split('_')[0]  # Extract just the username part
        file_base = os.path.splitext(originalFileName)[0]  # Remove extension
        
        print(f"Uploading video to Cloudinary: {video_filename} for user: {user_uid}")
        
        # Upload directly to Cloudinary
        try:
            upload_result = cloudinary.uploader.upload(
                video_filename,
                resource_type="video",
                folder=f"original_videos/{username}",
                public_id=file_base,
                overwrite=False
            )
            
            cloudinary_url = upload_result.get('secure_url')
            print(f"✅ Video uploaded to Cloudinary: {cloudinary_url}")
            
            # Now notify the main server with the Cloudinary URL instead of file path
            payload = {
                "video_url": cloudinary_url,
                "uid": user_uid
            }
            
            # Make the API call to the main server
            response = requests.post(
                SERVER_URL, 
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            # Check if the server processing was successful
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Video successfully processed by server: {result.get('videoUrl', 'No URL returned')}")
                return {"status": "success", "message": "Video uploaded and processed successfully", "response": result}
            else:
                print(f"❌ Server processing failed: {response.status_code} - {response.text}")
                return {"status": "error", "message": f"Server returned status code {response.status_code}", "response": response.text}
                
        except Exception as cloud_error:
            print(f"❌ Cloudinary upload error: {cloud_error}")
            return {"status": "error", "message": f"Cloudinary upload failed: {str(cloud_error)}"}
    
    except Exception as e:
        print(f"❌ Error in upload process: {e}")
        return {"status": "error", "message": str(e)}
# 4. Update endpoints to properly handle UID
@app.route('/verify', methods=['POST'])
def user_endpoint():
    """Start recording and switch to recording mode."""
    data = request.json
    name = data.get("name", "Unknown User")
    uid = data.get("uid")  # Get the UID from the request
    
    if not uid:
        print("⚠️ WARNING: No UID provided in verify request!")
    else:
        # Create a dedicated backup of the UID
        try:
            with open("uid_backup.txt", 'w') as f:
                f.write(uid)
            print(f"✅ Created UID backup file with: {uid}")
        except Exception as e:
            print(f"❌ Error creating UID backup: {e}")

    # Start recording and switch from mainApp.py
    verify_user(name, uid)

    return jsonify({"status": "received", "name": name, "uid": uid})

@app.route('/syncTimer', methods=['GET'])
def sync_timer_endpoint():
    current_time = get_time()
    return jsonify({"time": current_time, "is_running": is_timer_running}), 200

@app.route('/startTimer', methods=['POST'])
def start_timer_endpoint():
    """Start the timer and initiate the recording."""
    data = request.json
    name = data.get("name", "Unknown User")
    uid = data.get("uid")  # Get the UID from the request
    
    if not uid:
        print("⚠️ WARNING: No UID provided in startTimer request")
        # Try to read from our backup file
        if os.path.exists("uid_backup.txt"):
            try:
                with open("uid_backup.txt", 'r') as f:
                    uid = f.read().strip()
                print(f"Retrieved UID from backup file: {uid}")
            except Exception as e:
                print(f"❌ Error reading UID backup: {e}")
    
    # Start the timer and record.py with the provided name and UID
    # This will now also terminate mainApp.py
    start_timer(name, uid)

    return jsonify({"status": "Recording started successfully"}), 200

@app.route('/stopTimer', methods=['POST'])
def stop_timer_endpoint():
    """Stop recording, try to upload video, and open restart.py."""
    global restart_opened
    
    # Stop the recording (this now includes upload logic)
    stop_timer()

    # Open Restart.py if it hasn't been opened yet
    if not restart_opened:
        open_restart()

    return jsonify({"status": "Recording stopped, saved, and upload attempted. Opened Restart"}), 200

@app.route('/resetTimer', methods=['POST'])
def reset_timer_endpoint():
    """Reopens the record.py or Disconnect"""
    global recording_process, main_app_process, restart_opened
    
    # Get data from the current request
    data = request.json
    name = data.get("name", "Unknown User")
    uid = data.get("uid")  # Get UID from request
    
    if not uid:
        print("⚠️ WARNING: No UID provided in resetTimer request")
        # Try to read from our backup file first
        if os.path.exists("uid_backup.txt"):
            try:
                with open("uid_backup.txt", 'r') as f:
                    uid = f.read().strip()
                print(f"Retrieved UID from backup file: {uid}")
            except Exception as e:
                print(f"❌ Error reading UID backup: {e}")
        
        # If still not found, try status file
        if not uid and os.path.exists(STATUS_FILE):
            try:
                with open(STATUS_FILE, 'r') as f:
                    status_data = json.load(f)
                    if "uid" in status_data:
                        uid = status_data["uid"]
                        print(f"Retrieved UID from status file: {uid}")
            except Exception as e:
                print(f"❌ Error reading status for UID: {e}")
    
    reset_timer()

    # Open Record.py
    if recording_process is None:
        print("Reopening record.py")
        # Reset restart flag
        restart_opened = False
        
        # Call start_timer with both name and uid
        start_timer(name, uid)
        return jsonify({"status": "Recording started successfully"}), 200
  
    # Returns to MainApp
    else:
        return logout_endpoint()

@app.route('/logout', methods=['POST'])
def logout_endpoint():
    """Reset timer and return to mainApp."""
    global main_app_process, restart_opened, restart_process

    print("➡️ Logout request received")  # Debugging log

    try:
        # Stop any recording and reset timer
        stop_timer()
        
        # Close restart.py if it's running
        with restart_lock:
            if restart_process and restart_process.poll() is None:
                try:
                    print("Terminating restart.py...")
                    restart_process.terminate()
                    restart_process.wait(timeout=5)
                except (subprocess.TimeoutExpired, Exception) as e:
                    print(f"Error terminating restart.py: {e}")
                    try:
                        restart_process.kill()
                        restart_process.wait()
                    except Exception as e2:
                        print(f"Error force killing restart.py: {e2}")
                restart_process = None
            
            # Also check for and kill any other restart.py instances
            for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
                try:
                    if proc.info['cmdline'] and any('restart.py' in cmd for cmd in proc.info['cmdline']):
                        print(f"Found additional restart.py process (PID: {proc.info['pid']}). Terminating...")
                        psutil.Process(proc.info['pid']).terminate()
                except Exception as e:
                    print(f"Error terminating extra restart.py process: {e}")
                    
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
    
@app.route('/uploadVideo', methods=['POST'])
def upload_video_endpoint():
    """API endpoint to upload the latest recorded video to the main server"""
    data = request.json
    video_filename = data.get("filename", None)  # Optional: specify a particular filename
    
    # Call the upload function
    result = upload_video(video_filename)
    
    if result.get("status") == "success":
        return jsonify(result), 200
    else:
        return jsonify(result), 500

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