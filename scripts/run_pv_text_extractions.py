"""Run the three remaining pinned offline text encoders sequentially."""
import subprocess,sys
for encoder in ('bge','gte','sentence_t5'):
    subprocess.run([sys.executable,'-B','scripts/extract_pv_text_encoders.py',encoder,'--device','mps'],check=True)
