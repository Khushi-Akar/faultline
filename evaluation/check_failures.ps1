# Injects each failure, shows which alerts fired, then resets. Takes about 25 minutes.
$close = "update incidents set state='escalated' where state not in ('resolved','escalated');"
$failures = "payment_down", "latency", "database_down", "queue_backlog", "bad_config", "notification_errors"

foreach ($f in $failures) {
  docker compose exec control-db psql -U faultline -d faultline -q -c $close
  docker compose run --rm injector inject $f
  Start-Sleep 100
  Write-Host "=== $f ==="
  $i = Invoke-RestMethod http://localhost:8010/incidents
  if ($i -and $i[0].state -eq "open") {
    $t = (Invoke-RestMethod "http://localhost:8010/incidents/$($i[0].id)").timeline
    $t | Where-Object { $_.type -eq "alert" } | ForEach-Object { Write-Host $_.detail }
  } else {
    Write-Host "NO ALERT"
  }
  docker compose run --rm injector reset
  Start-Sleep 150   # let old alerts clear before the next failure
}
docker compose exec control-db psql -U faultline -d faultline -q -c $close
