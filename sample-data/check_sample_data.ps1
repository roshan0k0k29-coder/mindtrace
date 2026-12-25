$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$findings = Get-Content (Join-Path $root 'findings.json') -Raw | ConvertFrom-Json
$messages = Get-Content (Join-Path $root 'messages.json') -Raw | ConvertFrom-Json
$themes = @('sleep', 'work', 'relationships')
$sentiments = @('positive', 'neutral', 'negative', 'mixed')

if ($findings.Count -ne 15) { throw "findings.json must have exactly 15 objects; got $($findings.Count)" }
$messageById = @{}
foreach ($message in $messages) {
    if (-not $message.message_id -or $messageById.ContainsKey($message.message_id)) { throw "message_id must be a nonempty unique string: $($message.message_id)" }
    if (-not $message.timestamp -or -not $message.text) { throw "message $($message.message_id) is missing a timestamp or text" }
    try { [void][DateTimeOffset]::ParseExact($message.timestamp, "yyyy-MM-dd'T'HH:mm:ss'Z'", [Globalization.CultureInfo]::InvariantCulture) } catch { throw "invalid UTC timestamp for $($message.message_id)" }
    $messageById[$message.message_id] = $message
}

$instants = @()
foreach ($finding in $findings) {
    if ($finding.theme -notin $themes) { throw "unsupported theme: $($finding.theme)" }
    if ($finding.sentiment -notin $sentiments) { throw "unsupported sentiment: $($finding.sentiment)" }
    if (-not $messageById.ContainsKey($finding.message_id)) { throw "missing source message: $($finding.message_id)" }
    $source = $messageById[$finding.message_id]
    if ($finding.timestamp -cne $source.timestamp) { throw "timestamp mismatch for $($finding.message_id)" }
    if (-not $finding.excerpt -or -not $source.text.Contains($finding.excerpt)) { throw "excerpt is not an exact substring for $($finding.message_id)" }
    try { $instants += [DateTimeOffset]::ParseExact($finding.timestamp, "yyyy-MM-dd'T'HH:mm:ss'Z'", [Globalization.CultureInfo]::InvariantCulture) } catch { throw "invalid UTC timestamp for finding $($finding.message_id)" }
}

$span = ($instants | Measure-Object -Maximum).Maximum - ($instants | Measure-Object -Minimum).Minimum
if ($span.TotalDays -lt 28) { throw 'findings must span at least 4 weeks' }
Write-Output "PASS: $($findings.Count) findings, $($messages.Count) source messages; IDs, timestamps, excerpts, and 4-week spread are valid."
