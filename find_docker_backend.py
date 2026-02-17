import os

for root, _dirs, files in os.walk(".", topdown=True):
    if "Dockerfile.backend" in files:
        print(os.path.join(root, "Dockerfile.backend"))
        break
