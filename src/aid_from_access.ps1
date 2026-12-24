# Pull the grant and loan columns out of the IPEDS 2023-24 Access database (which holds aid for 2022-23).
# Needs the 64-bit Microsoft Access driver. Usage: pwsh src/aid_from_access.ps1 path\to\IPEDS202324.accdb
param([Parameter(Mandatory)][string]$Db)
$c = New-Object System.Data.Odbc.OdbcConnection("Driver={Microsoft Access Driver (*.mdb, *.accdb)};Dbq=$((Resolve-Path $Db).Path);ReadOnly=1;"); $c.Open()
$cmd = $c.CreateCommand(); $cmd.CommandText = "SELECT UNITID, ANYAIDP, AGRNT_P, PGRNT_P, IGRNT_P, IGRNT_A, LOAN_P FROM [sfa2223_p1]"
$d = New-Object System.Data.DataTable; $d.Load($cmd.ExecuteReader()); $c.Close()
$d | Export-Csv "$PSScriptRoot\..\data\raw\sfa2223_final.csv"
