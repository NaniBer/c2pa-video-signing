import subprocess, uuid, shutil
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

# --- Basic FFmpeg Check at Startup ---
if not shutil.which("ffmpeg"):
    raise RuntimeError("ffmpeg not found in PATH. Please install it to proceed.")

app = FastAPI()
SIGNED_DIR = Path("files")
SIGNED_DIR.mkdir(exist_ok=True)

MANIFEST_PATH = Path("manifests/minimal.json")

app.mount("/files", StaticFiles(directory=SIGNED_DIR), name="files")

@app.post("/sign")
async def sign_video(file: UploadFile = File(...)):
    # 1. Save uploaded video
    id = uuid.uuid4().hex[:8]
    input_filename = f"input-{id}{Path(file.filename).suffix}"
    input_path = SIGNED_DIR / input_filename
    
    with open(input_path, "wb") as f:
        f.write(await file.read())

    # 2. Standardize the video format for C2PA tool compatibility
    standardized_path = SIGNED_DIR / f"standardized-{id}.mp4"
    
    # This ffmpeg command will re-mux the video into a standard MP4 container.
    # -c:v copy: Copies the video stream without re-encoding, preserving quality.
    # -c:a copy: Copies the audio stream without re-encoding.
    # -pix_fmt yuv420p: Ensures a widely compatible pixel format.
    ffmpeg_cmd = [
        "ffmpeg",
        "-i", str(input_path),
        "-c:v", "copy",
        "-c:a", "copy",
        "-pix_fmt", "yuv420p",
        str(standardized_path)
    ]
    
    try:
        subprocess.run(
            ffmpeg_cmd,
            check=True,
            capture_output=True
        )
        print(f"Successfully standardized {input_path.name} to {standardized_path.name}")
    except subprocess.CalledProcessError as e:
        # If the initial standardization fails, try a more robust approach with re-encoding
        # This is a fallback for more problematic video files.
        print(f"Initial standardization failed for {input_path.name}. Retrying with re-encoding.")
        fallback_ffmpeg_cmd = [
            "ffmpeg",
            "-i", str(input_path),
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "128k",
            "-pix_fmt", "yuv420p",
            str(standardized_path)
        ]
        try:
            subprocess.run(
                fallback_ffmpeg_cmd,
                check=True,
                capture_output=True
            )
            print(f"Successfully converted {input_path.name} with re-encoding.")
        except subprocess.CalledProcessError as e:
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "message": "FFmpeg processing failed.",
                    "detail": e.stderr.decode()
                }
            )

    # Output base name for signed files
    base_name = f"video-signed-{id}"
    out_video_path = SIGNED_DIR / f"{base_name}.mp4"
    manifest_out_path = SIGNED_DIR / f"{base_name}.manifest.json"

    # 3. Sign the standardized video
    cmd = [
        "c2patool",
        "--output", str(out_video_path),
        "--manifest", str(MANIFEST_PATH),
        str(standardized_path)
    ]

    try:
        subprocess.check_output(cmd, stderr=subprocess.STDOUT)
    except subprocess.CalledProcessError as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": "C2PA signing failed",
                "detail": e.output.decode()
            }
        )

    # Extract manifest as JSON
    dump_cmd = [
        "c2patool",
        str(out_video_path),
        "--dump", str(manifest_out_path)
    ]
    subprocess.run(dump_cmd)

    # Build URLs for client
    download_url = f"http://localhost:8000/download/{out_video_path.name}"
    manifest_url = f"http://localhost:8000/download/{manifest_out_path.name}"

    return {
        "status": "ok",
        "message": "C2PA signing succeeded in embedded mode.",
        "links": {
            "download_url": download_url,
            "manifest_url": manifest_url,
            "mode": "embedded"
        }
    }

@app.get("/download/{filename}")
async def download_file(filename: str, background_tasks: BackgroundTasks):
    file_path = SIGNED_DIR / filename
    if not file_path.exists():
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "File not found"}
        )

    # Function to delete all associated files after sending
    def cleanup_files(path_to_signed_file: Path):
        try:
            base_id = path_to_signed_file.stem.replace("video-signed-", "")
        except (IndexError, ValueError):
            print(f"Could not determine base ID from filename: {path_to_signed_file.name}")
            return
            
        print(f"Cleaning up files for ID: {base_id}")
        
        # List of all possible files created during the process for this ID
        files_to_delete = [
            path_to_signed_file,
            SIGNED_DIR / f"video-signed-{base_id}.manifest.json",
            SIGNED_DIR / f"standardized-{base_id}.mp4",
        ]
        
        # Also, find and delete the original input file, which could have various extensions
        for p in SIGNED_DIR.glob(f"input-{base_id}.*"):
            files_to_delete.append(p)

        for path in files_to_delete:
            if path.exists():
                try:
                    path.unlink()
                    print(f"Deleted: {path}")
                except OSError as e:
                    print(f"Error deleting file {path}: {e}")

    background_tasks.add_task(cleanup_files, file_path)

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )

@app.get("/")
async def root():
    return {"message": "C2PA Video Signing API is running."}