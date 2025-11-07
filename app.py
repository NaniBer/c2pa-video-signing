import subprocess, uuid
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

app = FastAPI()
SIGNED_DIR = "files"
app.mount("/files", StaticFiles(directory=SIGNED_DIR), name="files")

@app.post("/sign")
async def sign_video():
    input_path = "video.mp4"
    manifest_path = "manifests/minimal.json"

    # Generate unique base name for output files
    base_name = f"video-signed-{uuid.uuid4().hex[:8]}"
    out_path = f"{SIGNED_DIR}/{base_name}.mp4"
    manifest_out_path = f"{SIGNED_DIR}/{base_name}.manifest.json"

    # Run c2patool
    cmd = [
        "c2patool",
        "--output", out_path,
        "--manifest", manifest_path,
        input_path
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

    # Build URLs
    download_url = f"http://localhost:8000/files/{Path(out_path).name}"
    manifest_url = f"http://localhost:8000/files/{Path(manifest_out_path).name}"

    return {
        "status": "ok",
        "message": "C2PA signing succeeded in embedded mode.",
        "links": {
            "download_url": download_url,
            "manifest_url": manifest_url,
            "mode": "embedded"
        }
    }
