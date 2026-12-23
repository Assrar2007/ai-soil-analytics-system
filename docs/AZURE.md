# Deploying to Azure

**STATUS: NOT YET DONE.** These steps have not been run. Everything they rely
on has been verified separately — the image builds and serves in CI, and the
compose stack comes up, writes and reads a record, and survives a restart — but
the Azure deployment itself has not happened. Treat the first run as the real
test, and update this line when it works.

The approach here is a plain **virtual machine running `docker compose`**,
rather than Container Apps or App Service. Reason: the compose stack is already
proven in CI, so a VM deployment is the one path where the thing being deployed
is the thing that was tested. Container Apps needs a registry, a separate
managed database and its own networking, which is three more places to fail.

---

## Before you start

| | |
|---|---|
| Azure account | $100 student credit, no card |
| Repository | pushed to GitHub |
| **Model weights** | `ml/models/soil_cnn.pt`, 16 MB, **git-ignored — not in the repo** |
| SSH | built into Windows 10/11 |

### Cost

A **B2s** VM (2 vCPU, 4 GB) is roughly $30/month, so your credit covers about
three months. **Stop the VM in the portal when you are not demonstrating** —
a stopped (deallocated) VM costs nothing for compute.

4 GB is the floor. With `INSTALL_ML=true` the container holds PyTorch and
EfficientNet-B0 in memory; 2 GB will be killed by the OOM reaper mid-request.

---

## 1. Create the VM

Portal → **Virtual machines** → **Create**.

| Field | Value |
|---|---|
| Image | Ubuntu Server 24.04 LTS |
| Size | **Standard_B2s** (2 vCPU, 4 GB) |
| Authentication | SSH public key |
| Username | `azureuser` |
| Inbound ports | SSH (22) and HTTP (80) |
| Disk | 30 GB — the ML image is ~3 GB and Docker keeps layers |

Download the private key when prompted. It is shown once.

## 2. Open port 8000

The app serves on 8000. Networking → **Network settings** → **Create port rule**
→ Inbound → Destination port `8000`, TCP, Allow.

> Later, put nginx or Caddy in front on port 80 with TLS. Section 7.

## 3. Connect

```powershell
ssh -i C:\path\to\your-key.pem azureuser@YOUR_VM_IP
```

If it refuses the key as too open, in PowerShell:

```powershell
icacls C:\path\to\your-key.pem /inheritance:r /grant:r "$($env:USERNAME):(R)"
```

## 4. Install Docker

```bash
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
exit
```

SSH back in — the group change needs a new session. Check:

```bash
docker run --rm hello-world
```

## 5. Get the code

The repository is private, so clone with a token:

GitHub → Settings → Developer settings → **Personal access tokens (classic)** →
Generate, scope **repo**, short expiry.

```bash
git clone https://github.com/Assrar2007/ai-soil-analytics-system.git
cd ai-soil-analytics-system
```

Username is your GitHub name; **password is the token**.

> Delete the token afterwards. It is a key to every repository you own, sitting
> on a machine exposed to the internet.

## 6. The model weights — the step everyone misses

`ml/models/soil_cnn.pt` is git-ignored, so the clone does **not** have it, and
the CNN will report unavailable however much RAM the VM has.

From your Windows machine, in a new terminal:

```powershell
scp -i C:\path\to\your-key.pem "C:\Users\tufga\Downloads\AI_Soil_Analytics_System (9)\AI_Soil_Analytics_System\ml\models\soil_cnn.pt" azureuser@YOUR_VM_IP:~/ai-soil-analytics-system/ml/models/
scp -i C:\path\to\your-key.pem "C:\Users\tufga\Downloads\AI_Soil_Analytics_System (9)\AI_Soil_Analytics_System\ml\models\soil_cnn.json" azureuser@YOUR_VM_IP:~/ai-soil-analytics-system/ml/models/
```

Back on the VM, confirm:

```bash
ls -la ml/models/soil_cnn.pt    # ~16 MB
```

## 7. Configure and start

```bash
cat > .env <<'EOF'
POSTGRES_PASSWORD=<a long random password>
SECRET_KEY=<paste the output of the command below>
SARVAM_API_KEY=<your key, or leave empty>
INSTALL_ML=true
EOF
```

Generate the secret:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

> `INSTALL_ML=true` is what makes the CNN work. Without it the stack starts
> faster and classifies nothing.

```bash
docker compose up --build -d
```

**The first build takes 10–20 minutes** — it downloads PyTorch. Watch it:

```bash
docker compose logs -f app
```

## 8. Check every feature

```bash
curl -s http://127.0.0.1:8000/api/health
curl -s http://127.0.0.1:8000/api/voice/status
```

Health must report `"database":"ok"`. Then open
`http://YOUR_VM_IP:8000` in a browser and verify, in order:

- [ ] Register and log in
- [ ] Record a soil test — values, badges, interpretation
- [ ] Upload a soil photo — validation, before/after, colour statistics
- [ ] **Soil type panel shows a prediction** ← the one that proves `INSTALL_ML`
- [ ] **Show Grad-CAM** returns a heatmap, not a 409
- [ ] Full analysis — deficiency, SHAP bars, fusion reporting `fused: true`
- [ ] Crop advisory — ranking, fertiliser quantities, **Download PDF**
- [ ] Trends — needs 3+ tests over 60+ days before a trend appears
- [ ] Switch to Kannada, press **Listen** — "Spoken by Sarvam AI"
- [ ] Install as a PWA, go offline, confirm the shell loads

The soil-type and Grad-CAM rows are the ones most likely to fail. If they do,
`docker compose exec app python -c "import torch; print(torch.__version__)"` —
no torch means the image was built with `INSTALL_ML=false`, so fix `.env` and
`docker compose up --build -d` again.

## 9. HTTPS, if you want a shareable link

Camera capture needs HTTPS on most browsers from a non-localhost origin, so
**without this the Use camera button will not work for anyone but you.**

This is how the live deployment at
<https://soil-analytics.eastasia.cloudapp.azure.com> is set up. Caddy runs as a
fourth container and gets a Let's Encrypt certificate by itself.

1. **DNS name.** Portal → the VM's public IP → **Configuration** → DNS name
   label. Azure keeps this name pointed at the VM even when a stop and start
   changes its IP address.
2. **Ports.** Network security group: allow inbound 80 and 443 from Any. Keep
   22 limited to your own IP.
3. **Hostname.** Put your DNS name in `deploy/azure/Caddyfile`.
4. **Start with the Azure overlay**, which adds Caddy and mounts the CNN weights:

```bash
docker compose -f docker-compose.yml -f deploy/azure/docker-compose.azure.yml up -d
docker compose logs caddy | tail -15
```

The app container stays bound to 127.0.0.1:8000, so only Caddy is reachable
from outside. Port 80 redirects to 443.

---

## What this deployment does and does not prove

**Proves:** the container runs outside a test harness, the compose stack works
on a real host, the app serves over the public internet, and every feature
including the CNN works somewhere other than a laptop.

**Does not prove:** anything about S3 — images still go to a Docker volume on
this VM's disk. Object storage remains tested against the S3 protocol only. It
is also a single VM with no redundancy, no backups and no monitoring, which is
a demonstration deployment and not a production one. Say so.

## Stopping the bill

Portal → the VM → **Stop**, and wait for **Stopped (deallocated)**. That ends
the compute charge. The OS disk and the public IP keep billing while the VM is
stopped: on the Azure for Students subscription this came to about ₹20 a day
(₹87 over the first four days, of which compute was only ₹7.61). Only deleting
the resource group brings the cost to zero.

Start the VM again before a demonstration; the containers come back on their
own because of `restart: unless-stopped`. If your home IP has changed, update
the SSH rule's source before connecting.
