# Run from the repository root after `docker compose up -d`.
$ErrorActionPreference = "Stop"
$dest = Join-Path "backups" (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Force -Path $dest | Out-Null
docker compose exec -T postgres pg_dump -U researchhub -Fc researchhub -f /tmp/researchhub.dump
docker compose cp postgres:/tmp/researchhub.dump (Join-Path $dest "researchhub.dump")
Copy-Item -Recurse "storage\uploads" (Join-Path $dest "uploads")
Write-Output "Backup written to $dest"
Write-Output "This backup contains your documents and extracted text."
