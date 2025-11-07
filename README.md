# C2PA Video Signing Assignment

## Overview

This project demonstrates how to embed C2PA content credentials into a video file. Content Credentials allow creators to attach verifiable metadata that records provenance information such as authorship, creation tools, and descriptive context. The primary objective of this assignment was to understand the workflow of creating a manifest, embedding it into a video, and verifying the result with available authenticity tools.

## Files Included

- `video.mp4` . Original video file without embedded metadata
- `manifests/minimal.json` . C2PA manifest containing the metadata assertions
- `files/video-signed-700218be.mp4` . Output video with embedded C2PA credentials
- `app.py` . FastAPI application used to automate the signing process
- `requirements.txt` . Python dependency list
- `README.md` . Project documentation

## Tools and Technologies

- **c2patool** . Used to embed signed content credentials into the video file
- **FastAPI** . Exposes a signing endpoint to allow automated processing
- **Adobe Content Authenticity Verifier** . Used to verify presence of embedded credentials

## Process Summary

1. A manifest was constructed in JSON format specifying:
   - Claim generator tool name
   - "Created with" attribution identifying NotebookLM as the AI system involved
   - IPTC descriptive metadata including title, creator name, and project description
2. The video was processed using `c2patool` through a FastAPI endpoint to embed the manifest.
3. The signed output was uploaded to Adobe Content Authenticity Verifier to confirm that the credentials are embedded.

## Verification Results

The verification tool detected that the signed video contains valid C2PA metadata.  
The issuing certificate was identified as a **test signing certificate**, resulting in an **Unrecognized Issuer** notice.  
This is expected when using default or development certificates.

The key outcome is confirmed:  
**The video now contains embedded and detectable C2PA provenance metadata.**

---

## Setup Instructions

### Install Python Dependencies

```

pip install -r requirements.txt

```

### Install c2patool

Download and install from:
https://github.com/contentauth/c2pa-tools/releases

Ensure `c2patool` is available on the system PATH.

### Run the API

```

uvicorn app:app --reload

```

Server runs at:

```

[http://127.0.0.1:8000](http://127.0.0.1:8000)

```

---

## Example Usage

Call the signing endpoint:

```

curl -X POST [http://127.0.0.1:8000/sign](http://127.0.0.1:8000/sign)

```

A success response returns a link to download the signed video:

```json
{
  "status": "ok",
  "links": {
    "download": "http://localhost:8000/files/video-signed-700218be.mp4"
  }
}
```

---

## Directory Structure

```
├── video.mp4
├── manifests/
│   └── minimal.json
├── files/
│   └── video-signed-700218be.mp4
├── app.py
├── requirements.txt
└── README.md
```

---

## Limitations and Next Steps

- The signing was completed using a **test certificate**.
  For production or public authenticity verification, a trusted certificate issued by a recognized authority must be used.
- This implementation serves as a **demonstration of the C2PA embedding and verification workflow**.
  Production deployment would require certificate management, multi-asset claims, and possibly integration with a publishing pipeline.

---

**Prepared by:**
**Nazrawit Berhanu**
