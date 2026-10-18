"""Raspberry Pi edge Flask supervisor daemon and hardware process manager."""

import glob
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
import cloudinary
import cloudinary.api
import cloudinary.uploader
from dotenv import load_dotenv
from flask import Flask, jsonify, request
import psutil
import requests

try:
    from smarter_fit.edge.config import EdgeConfig
    COMMAND_FILE = str(EdgeConfig.COMMAND_FILE)
    STATUS_FILE = str(EdgeConfig.STATUS_FILE)
    STATUS_BACKUP_FILE = str(EdgeConfig.STATUS_BACKUP_FILE)
    UID_BACKUP_FILE = str(EdgeConfig.UID_BACKUP_FILE)
    DEFAULT_SERVER_URL = EdgeConfig.SERVER_URL
    PACKAGE_ROOT = EdgeConfig.PACKAGE_ROOT
except ImportError:
    _runtime_dir = Path(__file__).resolve().parent.parent.parent.parent / ".runtime"
    _runtime_dir.mkdir(parents=True, exist_ok=True)
    COMMAND_FILE = str(_runtime_dir / "record_commands.json")
    STATUS_FILE = str(_runtime_dir / "record_status.json")
    STATUS_BACKUP_FILE = str(_runtime_dir / "status_backup.json")
    UID_BACKUP_FILE = str(_runtime_dir / "uid_backup.txt")
    DEFAULT_SERVER_URL = "https://pd20.onrender.com/uploadVideo"
    PACKAGE_ROOT = Path(__file__).resolve().parent

QR_APP_SCRIPT = str(PACKAGE_ROOT / "qr_app.py")
RECORDER_SCRIPT = str(PACKAGE_ROOT / "recorder.py")
RESTART_SCRIPT = str(PACKAGE_ROOT / "restart.py")

load_dotenv()

cloudinary.config(
    cloud_name=os.getenv('CLOUDINARY_CLOUD_NAME'),
    api_key=os.getenv('CLOUDINARY_API_KEY'),
    api_secret=os.getenv('CLOUDINARY_API_SECRET')
)

app = Flask(__name__)

# Global variables for process management and timer
main_app_process = None
verify_process = None
recording_process = None
restart_process = None
timer_start_time = None
is_timer_running = False
restart_opened = False
restart_lock = threading.Lock()


def is_process_running(script_names):
    """Check if any process matching script_names is currently running."""
    if isinstance(script_names, str):
        script_names = [script_names]

    try:
        for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info.get('cmdline')
                if cmdline and any(any(s in cmd for s in script_names) for cmd in cmdline):
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        return False
    except Exception as e:
        print(f"Error checking process: {e}")
        return False


def start_main_app():
    """Start the QR greeting application (qr_app.py) if not already active."""
    global main_app_process
    try:
        if is_process_running(['qr_app.py', 'mainApp.py']):
            print("qr_app.py is already running.")
            return

        print("Starting qr_app.py...")
        main_app_process = subprocess.Popen([sys.executable, QR_APP_SCRIPT])
        print("qr_app.py started.")
    except Exception as e:
        print(f"❌ Error running qr_app.py: {e}")


def verify_user(name, uid):
    """Save user verification state and dispatch start command."""
    global verify_process
    try:
        if not uid:
            print("⚠️ WARNING: Empty UID received in verify_user!")
            uid = "unknown_user"

        status_data = {
            "status": "verified",
            "name": name,
            "uid": uid,
            "timestamp": time.time(),
            "restart_opened": False
        }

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
    """Get elapsed workout recording time."""
    if is_timer_running and timer_start_time:
        return time.time() - timer_start_time
    return 0


def start_timer(name, uid=None):
    """Terminate greeting window and launch recorder.py."""
    global timer_start_time, is_timer_running, recording_process, restart_opened, main_app_process

    if main_app_process and main_app_process.poll() is None:
        print("Terminating qr_app.py...")
        try:
            main_app_process.terminate()
            main_app_process.wait(timeout=5)
        except (subprocess.TimeoutExpired, Exception) as e:
            print(f"Error terminating qr_app.py: {e}")
            try:
                main_app_process.kill()
                main_app_process.wait()
            except Exception as ex:
                print(f"Error force killing qr_app.py: {ex}")
        main_app_process = None
        print("qr_app.py terminated.")

    with restart_lock:
        restart_opened = False

    if not uid or uid == "unknown":
        print("⚠️ WARNING: Missing/unknown UID in start_timer, checking for previous value")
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

        if not previous_uid and os.path.exists(COMMAND_FILE):
            try:
                with open(COMMAND_FILE, 'r') as f:
                    command_data = json.load(f)
                    if "uid" in command_data and command_data["uid"] != "unknown":
                        previous_uid = command_data["uid"]
                        print(f"Retrieved previous UID from command: {previous_uid}")
            except Exception as e:
                print(f"❌ Error reading command file: {e}")

        if previous_uid:
            uid = previous_uid
        else:
            print("⚠️ No previous UID found, this will cause issues with video upload!")

    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, 'r') as f:
                old_status = json.load(f)
            with open(STATUS_BACKUP_FILE, 'w') as f:
                json.dump(old_status, f)
            print("✅ Backed up previous status")
        except Exception as e:
            print(f"❌ Error backing up status: {e}")

    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)

    try:
        command_data = {
            "command": "start",
            "name": name,
            "uid": uid,
            "timestamp": time.time()
        }
        with open(COMMAND_FILE, 'w') as f:
            json.dump(command_data, f)
        print(f"✅ Created command file with UID: {uid}")

        recording_process = subprocess.Popen([sys.executable, RECORDER_SCRIPT, name, uid if uid else "unknown"])
        print(f"✅ Started recording for {name} with UID: {uid}")

        status_data = {
            "status": "started",
            "name": name,
            "uid": uid,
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
        print(f"❌ Error starting recorder.py: {e}")

    if not is_timer_running:
        timer_start_time = time.time()
        is_timer_running = True
        print("Timer started.")


def send_command(command, data=None):
    """Send an IPC command to recorder.py via file."""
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
    """Read the status file from recorder.py."""
    if not os.path.exists(STATUS_FILE):
        return None

    try:
        with open(STATUS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        print(f"❌ Error reading status file: {e}")
        return None


def open_restart():
    """Safely open restart.py completion screen and notify recorder.py."""
    global restart_process, restart_opened

    with restart_lock:
        if restart_opened:
            print("⚠️ restart.py already opened according to flag")
            return

        if is_process_running(['restart.py']):
            print("⚠️ restart.py is already running according to process check")
            restart_opened = True
            return

        try:
            print("Opening restart.py...")
            restart_process = subprocess.Popen([sys.executable, RESTART_SCRIPT])
            restart_opened = True

            send_command("restart_opened")
            print("✅ Opened restart.py and notified recorder.py")
        except Exception as e:
            print(f"❌ Error opening restart.py: {e}")


def stop_timer():
    """Stop the workout timer, terminate recorder, and upload video."""
    global timer_start_time, is_timer_running, recording_process

    if is_timer_running:
        try:
            if send_command("stop"):
                print("Successfully sent stop command to recorder.py")
            else:
                print("Failed to send stop command")

            max_wait = 10
            video_saved = False
            video_filename = None

            for _ in range(max_wait):
                if recording_process and recording_process.poll() is not None:
                    break

                status_data = check_status()
                if status_data and status_data.get("status") == "saved":
                    video_saved = True
                    message = status_data.get("message", "")
                    if "Video saved as" in message:
                        video_filename = message.split("Video saved as ")[1].strip()
                    break
                elif status_data and status_data.get("status") == "closed":
                    break

                time.sleep(1)

            if recording_process and recording_process.poll() is None:
                print("Recording process still running. Terminating...")
                recording_process.terminate()
                try:
                    recording_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    recording_process.kill()
                    recording_process.wait()

            print("Attempting to find and upload the saved video...")

            if not video_filename:
                video_files = glob.glob("*.avi")
                if video_files:
                    video_filename = sorted(video_files, key=os.path.getctime, reverse=True)[0]
                    print(f"Found most recent video file: {video_filename}")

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
            if recording_process and recording_process.poll() is None:
                recording_process.terminate()
                try:
                    recording_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    recording_process.kill()
                    recording_process.wait()

        print("Recording stopped.")
        recording_process = None

        elapsed_time = time.time() - timer_start_time if timer_start_time else 0
        print(f"Timer stopped. Elapsed time: {elapsed_time} seconds.")
        timer_start_time = None
        is_timer_running = False
    else:
        print("No timer running.")


def reset_timer():
    """Reset timer and cleanup restart process."""
    global restart_process, restart_opened

    current_uid = None
    status_data = check_status()
    if status_data and "uid" in status_data:
        current_uid = status_data.get("uid")
        print(f"Preserved UID before reset: {current_uid}")

    stop_timer()

    with restart_lock:
        if restart_process and restart_process.poll() is None:
            print("Terminating restart.py...")
            try:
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
            restart_opened = False
            print("restart.py terminated.")
        else:
            print("No restart process running.")

        for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
            try:
                if proc.info['cmdline'] and any('restart.py' in cmd for cmd in proc.info['cmdline']):
                    print(f"Found additional restart.py process (PID: {proc.info['pid']}). Terminating...")
                    psutil.Process(proc.info['pid']).terminate()
            except Exception as e:
                print(f"Error terminating extra restart.py process: {e}")

        restart_opened = False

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
    """Background thread monitoring recorder state and triggering restart window."""
    last_status = None

    while True:
        if os.path.exists(STATUS_FILE):
            try:
                status_data = check_status()

                if status_data and status_data != last_status:
                    status = status_data.get("status")
                    name = status_data.get("name", "Unknown")
                    restart_already_opened = status_data.get("restart_opened", False)

                    print(f"Status update from recorder.py: {status} for {name}")

                    if status in ("completed", "closed", "saved"):
                        global is_timer_running, timer_start_time

                        if is_timer_running:
                            is_timer_running = False
                            timer_start_time = None

                        with restart_lock:
                            should_open_restart = (
                                not restart_opened and
                                not restart_already_opened and
                                not is_process_running(['restart.py']) and
                                (recording_process is None or recording_process.poll() is not None)
                            )

                        if should_open_restart:
                            open_restart()

                    last_status = status_data
            except Exception as e:
                print(f"Error in status monitor: {e}")

        time.sleep(1)


def upload_video(video_filename=None):
    """Upload recorded video to Cloudinary and notify main backend server."""
    server_url = os.getenv("SMARTERFIT_SERVER_URL", DEFAULT_SERVER_URL)

    try:
        if video_filename is None:
            status_data = check_status()
            if status_data and "message" in status_data:
                message = status_data.get("message", "")
                if "Video saved as" in message:
                    video_filename = message.split("Video saved as ")[1].strip()
                    print(f"Found video filename from status: {video_filename}")

        if video_filename is None or not os.path.exists(video_filename):
            video_files = glob.glob("*.avi")
            if video_files:
                video_filename = sorted(video_files, key=os.path.getctime, reverse=True)[0]
                print(f"Using most recent video file: {video_filename}")
            else:
                return {"status": "error", "message": "No video files found"}

        if not os.path.exists(video_filename):
            return {"status": "error", "message": f"Video file not found: {video_filename}"}

        user_uid = None

        if os.path.exists(STATUS_BACKUP_FILE):
            try:
                with open(STATUS_BACKUP_FILE, 'r') as f:
                    backup_data = json.load(f)
                    if "uid" in backup_data and backup_data["uid"] != "unknown":
                        user_uid = backup_data["uid"]
                        print(f"Retrieved UID from status backup: {user_uid}")
            except Exception as e:
                print(f"Failed to read backup status: {e}")

        if not user_uid or user_uid == "unknown":
            status_data = check_status()
            if status_data and "uid" in status_data and status_data["uid"] != "unknown":
                user_uid = status_data["uid"]
                print(f"Retrieved UID from status file: {user_uid}")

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

        if (not user_uid or user_uid == "unknown") and os.path.exists(UID_BACKUP_FILE):
            try:
                with open(UID_BACKUP_FILE, 'r') as f:
                    saved_uid = f.read().strip()
                    if saved_uid and saved_uid != "unknown":
                        user_uid = saved_uid
                        print(f"Retrieved UID from dedicated backup file: {user_uid}")
            except Exception as e:
                print(f"Failed to read UID backup file: {e}")

        if not user_uid or user_uid == "unknown":
            print("⚠️ ERROR: Failed to get valid UID from any source!")
            return {"status": "error", "message": "Cannot upload video without valid UID"}

        original_file_name = os.path.basename(video_filename)
        username = original_file_name.split('_')[0]
        file_base = os.path.splitext(original_file_name)[0]

        print(f"Uploading video to Cloudinary: {video_filename} for user: {user_uid}")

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

            payload = {
                "video_url": cloudinary_url,
                "uid": user_uid
            }

            response = requests.post(
                server_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )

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


@app.route('/verify', methods=['POST'])
def user_endpoint():
    data = request.json or {}
    name = data.get("name", "Unknown User")
    uid = data.get("uid")

    if not uid:
        print("⚠️ WARNING: No UID provided in verify request!")
    else:
        try:
            with open(UID_BACKUP_FILE, 'w') as f:
                f.write(uid)
            print(f"✅ Created UID backup file with: {uid}")
        except Exception as e:
            print(f"❌ Error creating UID backup: {e}")

    verify_user(name, uid)
    return jsonify({"status": "received", "name": name, "uid": uid})


@app.route('/syncTimer', methods=['GET'])
def sync_timer_endpoint():
    current_time = get_time()
    return jsonify({"time": current_time, "is_running": is_timer_running}), 200


@app.route('/startTimer', methods=['POST'])
def start_timer_endpoint():
    data = request.json or {}
    name = data.get("name", "Unknown User")
    uid = data.get("uid")

    if not uid:
        print("⚠️ WARNING: No UID provided in startTimer request")
        if os.path.exists(UID_BACKUP_FILE):
            try:
                with open(UID_BACKUP_FILE, 'r') as f:
                    uid = f.read().strip()
                print(f"Retrieved UID from backup file: {uid}")
            except Exception as e:
                print(f"❌ Error reading UID backup: {e}")

    start_timer(name, uid)
    return jsonify({"status": "Recording started successfully"}), 200


@app.route('/stopTimer', methods=['POST'])
def stop_timer_endpoint():
    global restart_opened
    stop_timer()

    if not restart_opened:
        open_restart()

    return jsonify({"status": "Recording stopped, saved, and upload attempted. Opened Restart"}), 200


@app.route('/resetTimer', methods=['POST'])
def reset_timer_endpoint():
    global recording_process, main_app_process, restart_opened

    data = request.json or {}
    name = data.get("name", "Unknown User")
    uid = data.get("uid")

    if not uid:
        print("⚠️ WARNING: No UID provided in resetTimer request")
        if os.path.exists(UID_BACKUP_FILE):
            try:
                with open(UID_BACKUP_FILE, 'r') as f:
                    uid = f.read().strip()
                print(f"Retrieved UID from backup file: {uid}")
            except Exception as e:
                print(f"❌ Error reading UID backup: {e}")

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

    if recording_process is None:
        print("Reopening recorder.py")
        restart_opened = False
        start_timer(name, uid)
        return jsonify({"status": "Recording started successfully"}), 200
    else:
        return logout_endpoint()


@app.route('/logout', methods=['POST'])
def logout_endpoint():
    global main_app_process, restart_opened, restart_process

    print("➡️ Logout request received")

    try:
        stop_timer()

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

            for proc in psutil.process_iter(attrs=['pid', 'name', 'cmdline']):
                try:
                    if proc.info['cmdline'] and any('restart.py' in cmd for cmd in proc.info['cmdline']):
                        print(f"Found additional restart.py process (PID: {proc.info['pid']}). Terminating...")
                        psutil.Process(proc.info['pid']).terminate()
                except Exception as e:
                    print(f"Error terminating extra restart.py process: {e}")

            restart_opened = False

        if main_app_process is None or main_app_process.poll() is not None:
            print("✅ Starting qr_app.py...")
            main_app_process = subprocess.Popen([sys.executable, QR_APP_SCRIPT])
        else:
            print("⚠️ qr_app.py is already running.")

        return jsonify({"status": "Logged out successfully"}), 200

    except Exception as e:
        print(f"❌ Error during logout: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/uploadVideo', methods=['POST'])
def upload_video_endpoint():
    data = request.json or {}
    video_filename = data.get("filename", None)

    result = upload_video(video_filename)

    if result.get("status") == "success":
        return jsonify(result), 200
    else:
        return jsonify(result), 500


if __name__ == '__main__':
    if os.path.exists(STATUS_FILE):
        os.remove(STATUS_FILE)
    if os.path.exists(COMMAND_FILE):
        os.remove(COMMAND_FILE)

    threading.Thread(target=start_main_app, daemon=True).start()
    threading.Thread(target=status_monitor, daemon=True).start()

    host = os.getenv("SMARTERFIT_EDGE_HOST", "0.0.0.0")
    port = int(os.getenv("SMARTERFIT_EDGE_PORT", 5000))
    app.run(host=host, port=port, debug=True)
