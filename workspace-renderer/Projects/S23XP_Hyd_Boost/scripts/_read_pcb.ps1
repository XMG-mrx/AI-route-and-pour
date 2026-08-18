$pcb = Get-Content "C:\Users\runxun.ma\.openclaw\workspace\placement\S23XP_Hyd_Boost.kicad_pcb" -Raw -Encoding UTF8

Write-Output "=== BOARD SETUP ==="
if ($pcb -match '\(thickness\s+(\S+)\)') {
    Write-Output ("Thickness: " + $Matches[1])
}
# Find layer section
$layers_match = [regex]::Match($pcb, '\(layers\s+\((.*?)\)\)', [RegexOptions]::Singleline)
if ($layers_match.Success) {
    Write-Output ("Layers found")
    $layer_count = ([regex]::Matches($layers_match.Value, '"([^"]+)"')).Count
    Write-Output ("Layer entries: $layer_count")
}

Write-Output "`n=== FOOTPRINTS ==="
$fp_matches = [regex]::Matches($pcb, '\(footprint\s+"([^"]+)"(.{0,200}?)\(attr\s')
$count = 0
foreach ($m in $fp_matches) {
    $count++
    # Extract at position
    if ($m.Value -match '\(at\s+(\S+)\s+(\S+)') {
        $pos = "$($Matches[1]), $($Matches[2])"
    } else { $pos = "N/A" }
    # Value
    if ($m.Value -match 'property "Value"\s+"([^"]+)"') {
        $val = $Matches[1]
    } else { $val = "N/A" }
    # Reference
    if ($m.Value -match 'property "Reference"\s+"([^"]+)"') {
        $ref = $Matches[1]
    } else { $ref = "N/A" }
    Write-Output "  [$count] $ref | $val | fp=$($m.Groups[1].Value) | pos=$pos"
}
Write-Output "Total footprints: $count"

Write-Output "`n=== TRACKS (segments) ==="
$seg_matches = [regex]::Matches($pcb, '\(segment\s+\(\s*start\s+([\d.]+)\s+([\d.]+)\)\s+end\s+([\d.]+)\s+([\d.]+)\)\s+\(width\s+([\d.]+)\)\s+\(layer\s+"([^"]+)"\)')
$seg_count = ($seg_matches | Measure-Object).Count
Write-Output "Track segments: $seg_count"
if ($seg_count -gt 0) {
    Write-Output "First 10:"
    for ($i = 0; $i -lt [Math]::Min(10, $seg_count); $i++) {
        $s = $seg_matches[$i]
        Write-Output "  ($($s.Groups[1].Value),$($s.Groups[2].Value))->($($s.Groups[3].Value),$($s.Groups[4].Value)) width=$($s.Groups[5].Value) layer=$($s.Groups[6].Value)"
    }
}

Write-Output "`n=== ZONES (pours) ==="
$zone_matches = [regex]::Matches($pcb, '\(zone\s+\(')
$zone_count = ($zone_matches | Measure-Object).Count
Write-Output "Zones: $zone_count"

Write-Output "`n=== VIAS ==="
$via_matches = [regex]::Matches($pcb, '\(via\s+\w+\s+\(\s*start\s+([\d.]+)\s+([\d.]+)\)\s+\(size\s+([\d.]+)\)\s+\(drill\s+([\d.]+)\)\s+\(layers\s+\(([^)]+)\)\)')
$via_count = ($via_matches | Measure-Object).Count
Write-Output "Vias: $via_count"

Write-Output "`n=== NO-CONNECT ITEMS ==="
$nc_matches = [regex]::Matches($pcb, '\(no_connect\)')
Write-Output "No-connect count: $($nc_matches.Count)"

Write-Output "`n=== UNCONNECTED ITEMS ==="
$uc_matches = [regex]::Matches($pcb, '\(unconnected\)')
Write-Output "Unconnected count: $($uc_matches.Count)"
