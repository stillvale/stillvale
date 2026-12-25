# Chooses a file in the open Windows file dialog.
param([Parameter(Mandatory)][string]$Path)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$element = [Windows.Automation.AutomationElement]
$type = [Windows.Automation.ControlType]

function Find($root, [hashtable]$properties) {
    $conditions = [Windows.Automation.Condition[]]@($properties.GetEnumerator() | ForEach-Object {
        [Windows.Automation.PropertyCondition]::new($element::"$($_.Key)Property", $_.Value)
    })
    $filter = if ($conditions.Count -gt 1) { [Windows.Automation.AndCondition]::new($conditions) } else { $conditions[0] }
    foreach ($attempt in 1..60) {
        $found = $root.FindFirst("Descendants", $filter)
        if ($found) { return $found }
        Start-Sleep -Milliseconds 500
    }
    throw "Not found: $($properties | Out-String)"
}

$dialog = Find $element::RootElement @{ ClassName = "#32770" }
$name = Find $dialog @{ AutomationId = "1148"; ControlType = $type::Edit }
$name.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).SetValue($Path)
$open = Find $dialog @{ AutomationId = "1"; ControlType = $type::Button }
$open.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
