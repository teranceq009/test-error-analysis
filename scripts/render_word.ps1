param([string]$InputFile = 'outputs/sample_mistake_sheet.docx', [string]$OutputDirectory = 'outputs/word_preview')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$taskDocumentPath = (Resolve-Path -LiteralPath $InputFile).Path
$taskRenderDirectory = [System.IO.Path]::GetFullPath((Join-Path (Get-Location).Path $OutputDirectory))
New-Item -ItemType Directory -Path $taskRenderDirectory -Force | Out-Null
$wordApplication = $null
$taskDocument = $null
try {
    $wordApplication = New-Object -ComObject Word.Application
    $wordApplication.Visible = $false
    $wordApplication.DisplayAlerts = 0
    $taskDocument = $wordApplication.Documents.Open($taskDocumentPath, $false, $true)
    $taskDocument.Repaginate()
    $taskDocument.ActiveWindow.View.Type = 3
    $taskDocument.ExportAsFixedFormat((Join-Path $taskRenderDirectory 'sample_mistake_sheet.pdf'), 17)
    $taskPageCount = $taskDocument.ComputeStatistics(2)
    for ($taskPageIndex = 1; $taskPageIndex -le $taskPageCount; $taskPageIndex++) {
        $taskPage = $taskDocument.ActiveWindow.Panes.Item(1).Pages.Item($taskPageIndex)
        [byte[]]$taskEmfBytes = $taskPage.EnhMetaFileBits
        $taskStream = New-Object System.IO.MemoryStream(,$taskEmfBytes)
        $taskMetafile = [System.Drawing.Image]::FromStream($taskStream)
        $taskBitmap = New-Object System.Drawing.Bitmap(1240,1754)
        $taskGraphics = [System.Drawing.Graphics]::FromImage($taskBitmap)
        $taskGraphics.Clear([System.Drawing.Color]::White)
        $taskGraphics.DrawImage($taskMetafile,0,0,1240,1754)
        $taskBitmap.Save((Join-Path $taskRenderDirectory ('page-{0:D2}.png' -f $taskPageIndex)),[System.Drawing.Imaging.ImageFormat]::Png)
        $taskGraphics.Dispose()
        $taskBitmap.Dispose()
        $taskMetafile.Dispose()
        $taskStream.Dispose()
    }
    Write-Output "Rendered $taskPageCount pages with native Word."
} finally {
    if ($null -ne $taskDocument) { $taskDocument.Close(0) }
    if ($null -ne $wordApplication) { $wordApplication.Quit() }
}
