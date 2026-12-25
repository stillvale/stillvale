# Chooses a file in the open Windows file dialog.
param([Parameter(Mandatory)][string]$Path)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$element = [Windows.Automation.AutomationElement]
Add-Type -Namespace Native -Name User32 -MemberDefinition @'
[DllImport("user32.dll", CharSet = CharSet.Unicode)]
public static extern IntPtr SendMessage(IntPtr window, uint message, IntPtr wParam, string lParam);
'@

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

# Other programs can have dialogs open too.
$dialog = Find $element::RootElement @{ ClassName = "#32770"; ProcessId = (Get-Process stillvale).Id }
$name = Find $dialog @{ AutomationId = "1148"; ClassName = "Edit" }
$open = Find $dialog @{ AutomationId = "1"; ClassName = "Button" }
$setText = 0x000C
$click = 0x00F5
[void][Native.User32]::SendMessage($name.Current.NativeWindowHandle, $setText, 0, $Path)
[void][Native.User32]::SendMessage($open.Current.NativeWindowHandle, $click, 0, $null)
