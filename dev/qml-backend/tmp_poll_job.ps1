$jobId = 'a89c710da78e40f68309dcb9198f06e2'
for ($i=0; $i -lt 60; $i++) {
    try {
        $r = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/job/$jobId"
        if ($r.job.status -eq 'completed' -or $r.job.status -eq 'failed') {
            $r | ConvertTo-Json -Depth 10
            break
        } else {
            Write-Host "Status: $($r.job.status) - waiting..."
        }
    } catch {
        Write-Host "poll error: $_"
    }
    Start-Sleep -Seconds 1
}
