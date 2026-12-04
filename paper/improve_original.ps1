$ErrorActionPreference = 'Stop'
$dir = 'D:\CA-QIS-Research\paper'
$src = Join-Path $dir 'CAQIS_Professional_Research_Paper.docx'
$out = Join-Path $dir 'CAQIS_Professional_Research_Paper_Improved.docx'
$pdf = Join-Path $dir 'CAQIS_Professional_Research_Paper_Improved.pdf'
Copy-Item $src (Join-Path $dir 'CAQIS_Professional_Research_Paper_PreImprovement_Backup.docx') -Force
Copy-Item (Join-Path $dir 'CAQIS_Professional_Research_Paper.pdf') (Join-Path $dir 'CAQIS_Professional_Research_Paper_PreImprovement_Backup.pdf') -Force
Copy-Item $src $out -Force
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
$d = $w.Documents.Open($out,$false,$false)
try {
  foreach($s in $d.Sections) {
    $s.PageSetup.TopMargin = $w.InchesToPoints(0.78)
    $s.PageSetup.BottomMargin = $w.InchesToPoints(0.78)
    $s.PageSetup.LeftMargin = $w.InchesToPoints(0.88)
    $s.PageSetup.RightMargin = $w.InchesToPoints(0.82)
    $s.PageSetup.HeaderDistance = $w.InchesToPoints(0.35)
    $s.PageSetup.FooterDistance = $w.InchesToPoints(0.35)
  }
  $normal = $d.Styles.Item('Normal')
  $normal.Font.Name = 'Cambria'; $normal.Font.Size = 10.5; $normal.Font.Color = 0
  $normal.ParagraphFormat.Alignment = 3
  $normal.ParagraphFormat.SpaceAfter = 6
  $normal.ParagraphFormat.SpaceBefore = 0
  $normal.ParagraphFormat.LineSpacingRule = 1
  $normal.ParagraphFormat.LineSpacing = 13.5
  $h1 = $d.Styles.Item('Heading 1')
  $h1.Font.Name = 'Cambria'; $h1.Font.Size = 16; $h1.Font.Bold = $true; $h1.Font.Color = 0
  $h2 = $d.Styles.Item('Heading 2')
  $h2.Font.Name = 'Cambria'; $h2.Font.Size = 12.5; $h2.Font.Bold = $true; $h2.Font.Color = 0
  $h3 = $d.Styles.Item('Heading 3')
  $h3.Font.Name = 'Cambria'; $h3.Font.Size = 11; $h3.Font.Bold = $true; $h3.Font.Italic = $true; $h3.Font.Color = 0
  for($ti=1; $ti -le $d.Tables.Count; $ti++) {
    $t=$d.Tables.Item($ti)
    $t.Range.Font.Name='Cambria'; $t.Range.Font.Size=8.5
    $t.Range.ParagraphFormat.SpaceAfter=2
    $t.Borders.Enable=1
    $t.Rows.AllowBreakAcrossPages=0
    try { $t.Rows.Item(1).Range.Font.Bold=$true; $t.Rows.Item(1).HeadingFormat=1 } catch {}
    try { $t.AutoFitBehavior(2) } catch {}
  }
  # Caption styling, with every original figure and chart retained.
  for($pi=1; $pi -le $d.Paragraphs.Count; $pi++) {
    $p=$d.Paragraphs.Item($pi); $tx=$p.Range.Text.Trim()
    if($tx -match '^(Figure|Fig\.)\s+\d+') {
      $p.Range.Font.Name='Cambria'; $p.Range.Font.Size=9; $p.Range.Font.Italic=$true
      $p.Range.ParagraphFormat.Alignment=1
      $p.Range.ParagraphFormat.SpaceBefore=3; $p.Range.ParagraphFormat.SpaceAfter=8
    }
  }
  # Add a short literature synthesis paragraph before the QUBO subsection.
  $find=$d.Content.Find; $find.ClearFormatting()
  $find.Text='2.4 QUBO and classical annealing as an optimization choice'
  $find.Forward=$true; $find.Wrap=0
  if($find.Execute()) {
    $r=$w.Selection.Range; $r.Collapse(1)
    $r.InsertBefore("Recent work reinforces the need to evaluate carbon-aware scheduling against service quality and practical solver cost rather than carbon totals alone. Piontek, Haghshenas and Aiello examine carbon-emission-aware job scheduling for Kubernetes deployments [11], while Bahreini, Tantawi and Tardieu report a multi-cluster Kubernetes implementation in Caspian [17]. A 2025 review by Asadov et al. identifies continuing gaps in network-energy accounting, forecasting, power mapping and embodied emissions [15]. These studies provide useful context for the narrower simulation-based contribution evaluated here.")
    $r.InsertParagraphBefore()
  }
  $refs = @"

[10] S. Kirkpatrick, C. D. Gelatt Jr., and M. P. Vecchi, â€œOptimization by Simulated Annealing,â€ Science, vol. 220, no. 4598, pp. 671â€“680, 1983, doi: 10.1126/science.220.4598.671.

[11] T. Piontek, K. Haghshenas, and M. Aiello, â€œCarbon emission-aware job scheduling for Kubernetes deployments,â€ The Journal of Supercomputing, vol. 80, pp. 549â€“569, 2024, doi: 10.1007/s11227-023-05506-7.

[12] ISO/IEC, ISO/IEC 21031:2024, Information technology â€” Software Carbon Intensity (SCI) specification, International Organization for Standardization, 2024.

[13] A. Lucas, â€œIsing formulations of many NP problems,â€ Frontiers in Physics, vol. 2, article 5, 2014, doi: 10.3389/fphy.2014.00005.

[14] J. Bowles, A. Dauphin, P. Huembeli, J. Martinez, and A. AcÃ­n, â€œQuadratic Unconstrained Binary Optimization via Quantum-Inspired Annealing,â€ Physical Review Applied, vol. 18, 034016, 2022, doi: 10.1103/PhysRevApplied.18.034016.

[15] N. Asadov, V. C. CoroamÄƒ, M. Franzil, S. Galantino, and M. Finkbeiner, â€œCarbon-Aware Spatio-Temporal Workload Shifting in Edgeâ€“Cloud Environments: A Review and Novel Algorithm,â€ Sustainability, vol. 17, no. 14, article 6433, 2025, doi: 10.3390/su17146433.

[16] J. Kristiansson, J. Delsing, and T. O. Timoudas, â€œCarbon-Aware Scheduling for Cyber-Physical Systems in the Edge-Cloud Continuum,â€ in Proc. IEEE International Conference on Industrial Cyber-Physical Systems (ICPS), 2025, doi: 10.1109/ICPS65515.2025.11087897.

[17] T. Bahreini, A. N. Tantawi, and O. Tardieu, â€œCaspian: A Carbon-aware Workload Scheduler in Multi-Cluster Kubernetes Environments,â€ in Proc. 32nd IEEE International Symposium on Modeling, Analysis, and Simulation of Computer and Telecommunication Systems (MASCOTS), 2024, pp. 1â€“8, doi: 10.1109/MASCOTS64422.2024.10786568.

[18] A. Hadary et al., â€œProtean: VM Allocation Service at Scale,â€ in Proc. 18th USENIX Symposium on Operating Systems Design and Implementation (OSDI), 2020, pp. 845â€“861.

[19] Microsoft, â€œAzure Traces for Packing 2020,â€ Azure Public Dataset documentation. The dataset documentation requests citation of the Protean OSDI 2020 paper [18]. Available: https://github.com/Azure/AzurePublicDataset/blob/master/AzureTracesForPacking2020.md.
"@
  $find=$d.Content.Find; $find.ClearFormatting()
  $find.Text='Reproducibility statement'; $find.Forward=$true; $find.Wrap=0
  if($find.Execute()) {
    $rr=$w.Selection.Range; $rr.Collapse(1)
    $rr.InsertBefore($refs + [Environment]::NewLine)
  }
  foreach($s in $d.Sections) {
    $hdr=$s.Headers.Item(1).Range
    $hdr.Text='CA-QIS | Carbon-Aware Edgeâ€“Cloud Workload Placement'
    $hdr.Font.Name='Cambria'; $hdr.Font.Size=8; $hdr.Font.Italic=$true
    $hdr.ParagraphFormat.Alignment=2
    $ftr=$s.Footers.Item(1).Range
    $ftr.Text='NUST CEME  |  '
    $ftr.Font.Name='Cambria'; $ftr.Font.Size=8
    $ftr.ParagraphFormat.Alignment=1
    $ftr.Collapse(0)
    $ftr.Fields.Add($ftr,33) | Out-Null
  }
  $d.Save()
  $pages=$d.ComputeStatistics(2); $tables=$d.Tables.Count; $images=$d.InlineShapes.Count
  $d.ExportAsFixedFormat($pdf,17)
  "SAVED DOCX=$out PDF=$pdf PAGES=$pages TABLES=$tables INLINE_IMAGES=$images"
} finally { $d.Close($false); $w.Quit() }
Get-Item $out,$pdf | Select-Object Name,Length,LastWriteTime
