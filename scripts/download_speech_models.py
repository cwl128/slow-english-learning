"""Restore public local-inference weights into this project, without editing other projects."""
from pathlib import Path
import os,json
ROOT=Path(__file__).resolve().parents[1];CACHE=ROOT/'.speech-work/model-cache'
os.environ['HF_HUB_OFFLINE']='0';os.environ['HF_HUB_DISABLE_TELEMETRY']='1';os.environ['HF_HUB_DISABLE_XET']='1'
ca=ROOT/'.speech-venv/lib/python3.12/site-packages/certifi/cacert.pem'
if ca.exists():os.environ['SSL_CERT_FILE']=str(ca)
from huggingface_hub import snapshot_download
models=[('mlx-community/Qwen3-TTS-12Hz-1.7B-Base-4bit','37e955a1deb861c088ae5f3a67043185f3d1a60c'),('mlx-community/Qwen3-ASR-0.6B-8bit',None)]
ready={}
for repo,revision in models:
 print('RESTORING '+repo,flush=True)
 path=snapshot_download(repo,revision=revision,cache_dir=str(CACHE),ignore_patterns=['*.png','*.jpg','*.gif'],max_workers=4)
 ready[repo]=path;print('READY '+repo+' '+path,flush=True)
 (ROOT/'.speech-work/local-models.json').write_text(json.dumps(ready,indent=2)+'\n')
