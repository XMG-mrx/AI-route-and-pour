# Inject routing entries into PCB file using PowerShell
# PowerShell's file operations produce files that kicad-cli can read

$projDir = "C:\Users\runxun.ma\.openclaw\workspace\Projects\S23XP_Hyd_Boost"
$origPcb = Join-Path $projDir "S23XP_Hyd_Boost.kicad_pcb"
$outPcb = Join-Path $projDir "S23XP_Hyd_Boost_routed.kicad_pcb"
$jsonPath = Join-Path $projDir "scripts\routing_entries.json"

# Copy original using PowerShell (this works with kicad-cli)
Copy-Item $origPcb $outPcb -Force
Write-Host "Copied: $outPcb ($((Get-Item $outPcb).Length) bytes)"

# Read JSON entries
$entries = Get-Content $jsonPath -Raw | ConvertFrom-Json
Write-Host "Entries: $($entries.Count)"

# Read original PCB content
$content = [System.IO.File]::ReadAllText($outPcb, [System.Text.Encoding]::UTF8)

# Find last ')'
$lastParen = $content.LastIndexOf(')')
$before = $content.Substring(0, $lastParen).TrimEnd()

# Generate s-expression entries
$lines = @()

foreach ($e in $entries) {
    $uid = [guid]::NewGuid().ToString()
    
    switch ($e[0]) {
        "zone" {
            $nn = $e[1]; $nc = $e[2]; $layer = $e[3]
            $x1 = $e[4]; $y1 = $e[5]; $x2 = $e[6]; $y2 = $e[7]
            $pri = $e[8]; $clr = $e[9]; $mt = $e[10]
            $lines += "`t(zone (net $nc `"$nn`") (layer `"$layer`") (tstamp `"$uid`")"
            $lines += "`t`t(hatch edge 0.508)"
            $lines += "`t`t(priority $pri)"
            $lines += "`t`t(connect_pads (clearance $clr))"
            $lines += "`t`t(min_thickness $mt)"
            $lines += "`t`t(fill yes (mode polygon) (thermal_relief_gap 0.254) (thermal_relief_copper_width 0.254))"
            $lines += "`t`t(polygon"
            $lines += "`t`t`t(pts (xy $x1 $y1) (xy $x2 $y1) (xy $x2 $y2) (xy $x1 $y2))"
            $lines += "`t`t)"
            $lines += "`t)"
        }
        "track" {
            $nn = $e[1]; $nc = $e[2]; $layer = $e[3]; $w = $e[4]
            $sx = $e[5]; $sy = $e[6]; $ex = $e[7]; $ey = $e[8]
            $lines += "`t(segment (start $sx $sy) (end $ex $ey) (width $w) (layer `"$layer`") (net $nc) (tstamp `"$uid`"))"
        }
        "via" {
            $nn = $e[1]; $nc = $e[2]; $vx = $e[3]; $vy = $e[4]; $vs = $e[5]; $vd = $e[6]
            $lines += "`t(via (at $vx $vy) (size $vs) (drill $vd) (layers `"F.Cu`" `"B.Cu`") (net $nc) (tstamp `"$uid`"))"
        }
    }
}

$entryText = $lines -join "`n"
$final = $before + "`n" + $entryText + "`n)`n"

# Write using PowerShell (UTF-8 without BOM)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText($outPcb, $final, $utf8NoBom)

Write-Host "Written: $((Get-Item $outPcb).Length) bytes"
Write-Host "Zones: $(($entries | Where-Object { $_[0] -eq 'zone' }).Count)"
Write-Host "Tracks: $(($entries | Where-Object { $_[0] -eq 'track' }).Count)"
Write-Host "Vias: $(($entries | Where-Object { $_[0] -eq 'via' }).Count)"
