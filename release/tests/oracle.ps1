param([string]$Src, [string]$CasesFile)
# Runs the Get-Tier of the original VIctory.ps1 on a JSON list of cases: the reference the Linux port is compared with.
$ErrorActionPreference='Stop'
$ast=[System.Management.Automation.Language.Parser]::ParseFile($Src,[ref]$null,[ref]$null)
foreach($v in '$Defaults','$Base'){ $a=$ast.Find({param($n) $n -is [System.Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -eq $v},$true); Invoke-Expression $a.Extent.Text }
$fn=$ast.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Get-Tier'},$true); Invoke-Expression $fn.Extent.Text
function Test-WideScreen { $false }
$UwDll='/nonexistent/x.dll'
$out=@()
foreach($c in (Get-Content $CasesFile -Raw | ConvertFrom-Json)){
  $s=[ordered]@{}; foreach($k in $Defaults.Keys){$s[$k]=$Defaults[$k]}
  foreach($p in $c.s.PSObject.Properties){$s[$p.Name]=$p.Value}
  $t=Get-Tier $c.hw $s $true  # no resolution mod: it is not set up on Linux
  $e=[ordered]@{}
  foreach($m in @($Base,$t.Env)){foreach($k in $m.Keys){$e[$k]=[string]$m[$k]}}
  $out+=[pscustomobject]@{env=$e;console=$t.Console;summary=$t.Summary}
}
$out | ConvertTo-Json -Depth 5 -AsArray
