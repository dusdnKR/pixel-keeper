param([Parameter(Mandatory=$true)][string]$Source, [Parameter(Mandatory=$true)][string]$Target)
$ErrorActionPreference = 'Stop'
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$word.AutomationSecurity = 3
$document = $null
try {
    $document = $word.Documents.Open($Source, $false, $true, $false)
    $document.ExportAsFixedFormat2($Target, 17, $false, 0, 0, 1, 1, 0, $true, $true, 0, $true, $true, $false, $true)
} finally {
    if ($document) { $document.Close(0) }
    $word.Quit()
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($word)
}
