# Pull a few columns out of an IPEDS Access database. Needs the 64-bit Microsoft Access driver and PowerShell 7.
#   src/from_access.ps1 path\to\IPEDS202324.accdb   writes data/raw/sfa2223_final.csv (financial aid, 2022-23)
#   src/from_access.ps1 path\to\IPEDS202425.accdb   writes data/raw/adm2024.csv (applications, fall 2024)
param([Parameter(Mandatory)][string]$Db)
$sql, $out = if ($Db -match '202425') { 'SELECT UNITID, APPLCN, ADMSSN FROM [ADM2024]', 'adm2024.csv' }
else { 'SELECT UNITID, ANYAIDP, AGRNT_P, PGRNT_P, IGRNT_P, IGRNT_A, LOAN_P FROM [sfa2223_p1]', 'sfa2223_final.csv' }
$c = New-Object System.Data.Odbc.OdbcConnection("Driver={Microsoft Access Driver (*.mdb, *.accdb)};Dbq=$((Resolve-Path $Db).Path);ReadOnly=1;"); $c.Open()
$cmd = $c.CreateCommand(); $cmd.CommandText = $sql
$d = New-Object System.Data.DataTable; $d.Load($cmd.ExecuteReader()); $c.Close()
$d | Export-Csv "$PSScriptRoot\..\data\raw\$out"
