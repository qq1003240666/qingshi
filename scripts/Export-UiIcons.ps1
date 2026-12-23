# Regenerate the small native tab and menu assets with PowerShell on Windows.
# Each glyph uses the same 32-unit grid. Only the transparent PNGs ship.
using namespace System.Windows.Media
using namespace System.Windows.Media.Imaging
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName PresentationCore
$staticDir = Join-Path $PSScriptRoot '../static'
$iconDir = Join-Path $staticDir 'icons'
[void][IO.Directory]::CreateDirectory($iconDir)

function Export-Glyph($name, [scriptblock]$draw, $size = 96, $columns = 1) {
    $visual = [DrawingVisual]::new()
    $ctx = $visual.RenderOpen()
    try {
        $ctx.PushTransform([ScaleTransform]::new($size / 32, $size / 32))
        & $draw
        $ctx.Pop()
    } finally { $ctx.Close() }
    $bitmap = [RenderTargetBitmap]::new(($size * $columns), $size, 96, 96, [PixelFormats]::Pbgra32)
    $bitmap.Render($visual)
    $png = [PngBitmapEncoder]::new()
    $png.Frames.Add([BitmapFrame]::Create($bitmap))
    $file = [IO.File]::Create((Join-Path $iconDir "$name.png"))
    try { $png.Save($file) } finally { $file.Dispose() }
}

function Draw-GlyphPath($path, $stroke, $fill = $null, $weight = 2.15) {
    $pen = $null
    if ($stroke) {
        $pen = [Pen]::new([Brush]$stroke, $weight)
        $pen.StartLineCap = $pen.EndLineCap = [PenLineCap]::Round
        $pen.LineJoin = [PenLineJoin]::Round
    }
    $ctx.DrawGeometry([Brush]$fill, $pen, [Geometry]::Parse($path))
}

# Selected tabs use a solid silhouette and reversed detail, even in grayscale.
foreach ($selected in $false, $true) {
    $ink = if ($selected) { '#8A4B2A' } else { '#806D57' }
    $body = if ($selected) { $ink }
    $detail = if ($selected) { '#FFF4D9' } else { $ink }
    $suffix = if ($selected) { '-active' } else { '' }
    $careerSuffix = if ($selected) { '-avtive' } else { '' } # Existing asset name in pages.json
    Export-Glyph "../navigationbar/career$careerSuffix" {
        Draw-GlyphPath 'M8 4H24Q27 4 27 7V28H8Q5 28 5 25V7Q5 4 8 4Z' $ink $body 2.4
        Draw-GlyphPath 'M11 4V27M16 11H22M16 16H20' $detail
        Draw-GlyphPath 'M3 10H7M3 16H7M3 22H7' $ink
    } 81
    Export-Glyph "../navigationbar/book$suffix" {
        Draw-GlyphPath 'M16 11V16M7 21V18Q7 16 9 16H23Q25 16 25 18V21' $ink $null 2.6
        Draw-GlyphPath 'M11.5 7.5a4.5 4.5 0 1 0 9 0a4.5 4.5 0 1 0 -9 0 M3 25a4 4 0 1 0 8 0a4 4 0 1 0 -8 0 M21 25a4 4 0 1 0 8 0a4 4 0 1 0 -8 0' $ink $body 2.4
    } 81
    Export-Glyph "../navigationbar/ai$suffix" {
        Draw-GlyphPath 'M3 14.5C3 8 8 3.5 16 3.5S29 8 29 14.5S24 25.5 16 25.5H14L6 29L7 22.8Q3 19.8 3 14.5Z' $ink $body 2.4
        Draw-GlyphPath 'M16 7Q17.2 13 23 14.5Q17.2 16 16 22Q14.8 16 9 14.5Q14.8 13 16 7Z' $null $detail
    } 81
    Export-Glyph "../navigationbar/discover$suffix" {
        Draw-GlyphPath 'M3 16A13 13 0 1 0 29 16A13 13 0 1 0 3 16Z' $ink $body 2.4
        Draw-GlyphPath 'M23 9L18.6 18.6L9 23L13.4 13.4Z' $detail $null 2
        Draw-GlyphPath 'M23 9L18.6 18.6L13.4 13.4Z' $null $detail
    } 81
    # profile.png doubles as the anonymous avatar throughout the app.
    $accountIcon = if ($selected) { 'profile-active' } else { 'account' }
    Export-Glyph "../navigationbar/$accountIcon" {
        Draw-GlyphPath 'M10 9A6 6 0 1 0 22 9A6 6 0 1 0 10 9Z M4.5 27C5 15.5 27 15.5 27.5 27Q27.5 28.5 26 28.5H6Q4.5 28.5 4.5 27Z' $ink $body 2.4
    } 81
}

# Warm paper, celadon, indigo and ochre.
$jade = '#34685F'
$mint = '#A8D6C3'
$blue = '#3F5D77'
$sky = '#B1CEDF'
$clay = '#934E36'
$peach = '#F4BB95'
$umber = '#855721'
$gold = '#EEC77B'
$plum = '#79546B'
$rose = '#E0B5C9'
$paper = '#FFFCF6'

Export-Glyph 'brush' {
    Draw-GlyphPath 'M11 19L24 4Q26 2 28 4Q30 6 28 8L14 22Z' $umber $gold 2
    Draw-GlyphPath 'M13 17L17 21' $umber $null 2
    Draw-GlyphPath 'M2 27Q6 26 6 22Q7 17 12 19Q17 21 14 26Q11 30 2 27Z' $jade $mint 2
} 64
Export-Glyph 'timeline' {
    Draw-GlyphPath 'M3 23H29 M9 22V15 M23 22V10' $umber $null 2.5
    Draw-GlyphPath 'M5 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0' $jade $mint 2.2
    Draw-GlyphPath 'M19 7a4 4 0 1 0 8 0a4 4 0 1 0 -8 0' $umber $gold 2.2
} 72
Export-Glyph 'comment' {
    Draw-GlyphPath 'M8 5H24Q29 5 29 10V19Q29 24 24 24H15L7 29V24Q3 24 3 19V10Q3 5 8 5Z' $jade $mint
    Draw-GlyphPath 'M10 12H22M10 17H18' $jade
} 72

Export-Glyph 'userManage' {
    Draw-GlyphPath 'M21 5.5A5 5 0 0 1 21 15.5M23 19Q29.5 20.5 29.5 26' $jade
    Draw-GlyphPath 'M7 10a5.5 5.5 0 1 0 11 0a5.5 5.5 0 1 0 -11 0 M3 27C3 16 22 16 22 27Z' $jade $mint
}
Export-Glyph 'message' {
    Draw-GlyphPath 'M6 6H26Q29 6 29 9V23Q29 26 26 26H6Q3 26 3 23V9Q3 6 6 6Z' $blue $sky
    Draw-GlyphPath 'M4 8L14 16Q16 17.6 18 16L28 8' $blue $paper
    Draw-GlyphPath 'M13.5 16a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0' $blue $gold 1.6
}
Export-Glyph 'avatar' {
    Draw-GlyphPath 'M6 11a6 6 0 1 0 12 0a6 6 0 1 0 -12 0 M3 27Q3 21 12 21Q21 21 21 27Z' $plum $rose
    Draw-GlyphPath 'M24.5 9Q25.3 14 30 15Q25.3 16 24.5 21Q23.6 16 19 15Q23.6 14 24.5 9Z' $plum $gold 1.8
    Draw-GlyphPath 'M22.5 3V6M21 4.5H24' $plum $null 1.8
}
Export-Glyph 'capsule' {
    Draw-GlyphPath 'M7 4C7 14 13 12 13 16S7 18 7 28H25C25 18 19 20 19 16S25 14 25 4Z' $umber $paper
    Draw-GlyphPath 'M9.5 11H22.5L16 16Z M9 27Q16 16 23 27Z' $null $gold
    Draw-GlyphPath 'M5 3.5H27M5 28.5H27' $umber $null 2.8
    Draw-GlyphPath 'M16 17V18' $umber $null 1.5
}
Export-Glyph 'org' {
    Draw-GlyphPath 'M16 10V15M7 21V17Q7 15 9 15H23Q25 15 25 17V21' $clay
    Draw-GlyphPath 'M11 3H21V10H11Z M2.5 21H11.5V28H2.5Z M20.5 21H29.5V28H20.5Z' $clay $peach
}
Export-Glyph 'engraving' {
    Draw-GlyphPath 'M6 10V5H11 M21 5H26V10 M6 22V27H11 M21 27H26V22' $blue
    Draw-GlyphPath 'M5 16C10 5 22 27 27 16C22 5 10 27 5 16Z' $blue $sky 2.2
}
Export-Glyph 'myspace' {
    Draw-GlyphPath 'M6 5H26Q29 5 29 8V24Q29 27 26 27H6Q3 27 3 24V8Q3 5 6 5Z' $jade $mint
    Draw-GlyphPath 'M3 11H29V24Q29 27 26 27H6Q3 27 3 24Z' $jade $paper
    Draw-GlyphPath 'M10 19L16 14L22 19M12 18V23H20V18' $jade $mint 1.9
    Draw-GlyphPath 'M7 8H7.1M11 8H11.1' $jade
}
Export-Glyph 'setting' {
    Draw-GlyphPath 'M13 27H6Q3 27 3 24V8Q3 5 6 5H23Q26 5 26 8V10' $jade $paper
    Draw-GlyphPath 'M9 13a3.5 3.5 0 1 0 7 0a3.5 3.5 0 1 0 -7 0 M6.8 22Q9 18 15 19.3' $jade $mint 1.9
    Draw-GlyphPath 'M17 28L18 23L26 15L30 19L22 27Z M24 17L28 21' $jade $mint 2
}
Export-Glyph 'storage' {
    Draw-GlyphPath 'M6 5H26Q29 5 29 8V24Q29 27 26 27H6Q3 27 3 24V8Q3 5 6 5Z' $umber $paper
    Draw-GlyphPath 'M3 23L11 15L18 22L22 18L29 24Q29 27 26 27H6Q3 27 3 23Z' $umber $gold
    Draw-GlyphPath 'M18 11.5a2.5 2.5 0 1 0 5 0a2.5 2.5 0 1 0 -5 0' $null $umber
}
Export-Glyph 'recharge' {
    Draw-GlyphPath 'M4 11V10Q4 8 7 7L21 3Q24 2 24 5V10' $clay $peach
    Draw-GlyphPath 'M4 10H25Q28 10 28 13V24Q28 27 25 27H7Q4 27 4 24Z' $clay $paper
    Draw-GlyphPath 'M29 15H22A3.5 3.5 0 0 0 22 22H29Z' $clay $peach
    Draw-GlyphPath 'M9 18.5H14M11.5 16V21' $clay
}
Export-Glyph 'invite' {
    Draw-GlyphPath 'M7 10a5.5 5.5 0 1 0 11 0a5.5 5.5 0 1 0 -11 0 M3 27C3 16 22 16 22 27Z' $jade $mint
    Draw-GlyphPath 'M25 10V18M21 14H29' $jade $null 2.6
}
Export-Glyph 'redeem' {
    Draw-GlyphPath 'M3 7H29V12A4 4 0 0 0 29 20V25H3V20A4 4 0 0 0 3 12Z' $clay $peach
    Draw-GlyphPath 'M20.5 8V10M20.5 15V17M20.5 22V24M10 13L13.5 16.5L17 13M13.5 16.5V20M10.5 17.5H16.5' $clay $null 1.8
}
Export-Glyph 'guide' {
    Draw-GlyphPath 'M16 8Q11 4 3 6V25Q11 23 16 27Q21 23 29 25V6Q21 4 16 8Z' $umber $paper
    Draw-GlyphPath 'M16 8V27Q21 23 29 25V6Q21 4 16 8Z' $umber $gold
    Draw-GlyphPath 'M7 12Q9 11.5 12 13 M7 17Q9 16.5 12 18' $umber $null 1.8
}
Export-Glyph 'receiveInvite' {
    Draw-GlyphPath 'M9 10H7L3 19V26Q3 28 5 28H27Q29 28 29 26V19L25 10H23' $blue
    Draw-GlyphPath 'M3 19H11Q12 23 16 23Q20 23 21 19H29V26Q29 28 27 28H5Q3 28 3 26Z' $blue $sky
    Draw-GlyphPath 'M16 3V15M11 10L16 15L21 10' $blue $null 2.5
}
Export-Glyph 'contact' {
    Draw-GlyphPath 'M4 17V15A12 12 0 0 1 28 15V20Q28 28 18 28H16' $blue
    Draw-GlyphPath 'M4 14H9V23H6Q3 23 3 20V17Q3 14 4 14Z M28 14H23V23H26Q29 23 29 20V17Q29 14 28 14Z' $blue $sky
    Draw-GlyphPath 'M14.5 28H17' $blue $null 3.8
}
Export-Glyph 'addToDesktop' {
    Draw-GlyphPath 'M19 4H9Q6 4 6 7V26Q6 29 9 29H21Q24 29 24 26V17' $jade $mint
    Draw-GlyphPath 'M13 24H17 M19 10H29M24 5V15' $jade $null 2.4
}
Export-Glyph 'about' {
    Draw-GlyphPath 'M3 16A13 13 0 1 0 29 16A13 13 0 1 0 3 16Z' $plum $rose
    Draw-GlyphPath 'M14 15H16.5V22H19M14 22H16.5' $plum $null 2.5
    Draw-GlyphPath 'M16 9.5V9.7' $plum $null 3.5
}
Export-Glyph 'journal' {
    Draw-GlyphPath 'M4 11Q4 8 7 8H24V29H7Q4 29 4 26Z' $null '#EAD8BA'
    Draw-GlyphPath 'M6 24V6Q6 3 9 3H23V26H9Q6 26 6 24Z' $umber $paper 1.3
    Draw-GlyphPath 'M6 24Q6 21.5 9 21.5H23 M10 3V21.5 M14 8H19M14 11H17' $umber $null 1.25
    Draw-GlyphPath 'M15 23L16 18L26 8Q27.5 6.5 29 8L30 9Q31.5 10.5 30 12L20 22Z' $jade $mint 1.4
    Draw-GlyphPath 'M24 10L28 14M16 18L20 22' $jade $null 1.4
} 144

# The two assistant views share the same audio controls.
Export-Glyph 'assistant' {
    Draw-GlyphPath 'M13 3Q15 14 25 17Q15 20 13 31Q11 20 1 17Q11 14 13 3Z' $null $paper
    Draw-GlyphPath 'M25 2V10M21 6H29' $paper $null 2.4
} 64
$speaker = 'M3 12H9L16 6V26L9 20H3Z'
Export-Glyph 'sound' {
    Draw-GlyphPath $speaker $clay $clay
    Draw-GlyphPath 'M21 11Q25 16 21 21M25 6.5Q33 16 25 25.5' $clay $null 2.8
} 72
Export-Glyph 'muted' {
    Draw-GlyphPath $speaker '#746A60' '#746A60'
    Draw-GlyphPath 'M22 13L28 19M28 13L22 19' '#746A60' $null 3
} 72
Export-Glyph 'pause' {
    Draw-GlyphPath 'M11 7V25M21 7V25' $paper $null 5
} 72
Export-Glyph 'microphone' {
    Draw-GlyphPath 'M11 8a5 5 0 0 1 10 0V15a5 5 0 0 1 -10 0Z M6 14A10 10 0 0 0 26 14M16 24V29M11 29H21' $paper $null 2.4
} 72
Export-Glyph 'recording' {
    Draw-GlyphPath 'M4 14V18M10 9V23M16 4V28M22 9V23M28 14V18' $paper $null 3
} 72

# Archive ornaments. Coordinates in multiples of one 32-unit tile.
Export-Glyph 'ink-vignette' {
    Draw-GlyphPath 'M0 19L11 11 14 13 18 10 26 17 36 21 56 21 65 16 68 17 81 7 85 10 94 4 96 6V24H0Z' $null '#35697464'
    Draw-GlyphPath 'M0 12L10 17 14 16 27 24 59 24 75 17 78 18 89 11 94 14 96 13V25H0Z' $null '#506A786A'
    Draw-GlyphPath 'M66 27Q81 25 86 21L89 22 96 18V27Z M0 23Q13 23 22 29H0Z' $null '#8772674F'
    Draw-GlyphPath 'M3 25Q9 22 6 16Q9 9 15 6 M7 17L16 12 22 14M8 14L4 9' '#A2594938' $null 1.2
    Draw-GlyphPath 'M0 11Q1 6 5 8Q7 7 9 11ZM7 8Q9 4 13 5Q17 0 21 5Q23 4 26 8ZM12 13Q15 9 18 11Q22 9 23 13L27 13Q30 11 33 15L22 15Z' $null '#B34B6052'
    Draw-GlyphPath 'M71 9A3 3 0 1 1 71 9.01Z' $null '#A8BD6344'
    Draw-GlyphPath 'M59 11q2 0 3 1q0 -1 2 -2 M65 7q1 0 2 1q0 -1 1 -1.5 M87 28h-12 M70 29h-8 M14 30h17' '#A76B5841' $null 0.38
} 96 3

Export-Glyph 'first-page' {
    Draw-GlyphPath 'M4 26Q32 23 60 26Q32 30 4 26' $null '#2D896B40'
    Draw-GlyphPath 'M12 11A8 8 0 1 1 12 11.01Z' $null '#F3DBB2'
    Draw-GlyphPath 'M12 15Q23 13 32 18Q42 13 52 15L55 26Q42 24 32 28Q22 24 9 26Z' '#806142' '#CCAF7B' 0.8
    Draw-GlyphPath 'M14 12Q25 11 32 17Q39 11 50 12L52 24Q41 22 32 27Q23 22 12 24Z M32 17V27' '#806142' '#FFF9E9' 0.7
    Draw-GlyphPath 'M17 16Q23 15 28 18M17 19Q22 18 26 20M36 18Q41 15 47 16M36 21Q41 18 47 19' '#C9AC7F' $null 0.65
    Draw-GlyphPath 'M41 20L44 19V29L42.5 27L41 30Z' $null '#A15038'
    Draw-GlyphPath 'M26 6Q30 6 31 9Q32 6 35 5M36 3Q38 3 39 5Q40 3 42 3' '#476D62' $null 0.9
    Draw-GlyphPath 'M5 24Q5 21 8 20Q9 23 5 24M57 23Q53 20 57 17Q60 19 57 23' $null '#779082'
} 80 2
