import subprocess, uuid
from pathlib import Path
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import BackgroundTasks



app = FastAPI()
SIGNED_DIR = Path("files")
SIGNED_DIR.mkdir(exist_ok=True)

MANIFEST_PATH = Path("manifests/minimal.json")

app.mount("/files", StaticFiles(directory=SIGNED_DIR), name="files")

@app.post("/sign")
async def sign_video(file: UploadFile = File(...)):
    # Save uploaded video
    id=uuid.uuid4().hex[:8]
    input_filename = f"input-{id}.mp4"
    input_path = SIGNED_DIR / input_filename

    with open(input_path, "wb") as f:
        f.write(await file.read())

    # Output base name
    base_name = f"video-signed-{id}"
    out_video_path = SIGNED_DIR / f"{base_name}.mp4"
    manifest_out_path = SIGNED_DIR / f"{base_name}.manifest.json"

    # Sign the video
    cmd = [
        "c2patool",
        "--output", str(out_video_path),
        "--manifest", str(MANIFEST_PATH),
        str(input_path)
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
        "--"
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
    base_id = filename.split(".")[0].replace("video-signed-", "")
    print(f"Download request for {file_path}")
    signed_video_path = file_path
    input_video_path = SIGNED_DIR / f"input-{base_id}.mp4"
    manifest_path = SIGNED_DIR / f"{base_id}.manifest.json"
    print(f"Associated input video: {input_video_path}")
    if not file_path.exists():
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": "File not found"}
        )

    # Function to delete file after sending
    def delete_file(path: Path):
        for path in [signed_video_path, input_video_path, manifest_path]:
            if path.exists():
                path.unlink()


    background_tasks.add_task(delete_file, file_path)

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )