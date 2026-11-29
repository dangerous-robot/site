---
title: Microsoft Copilot
subtitle: "Windows 11, and the Edge browser on Windows and Mac"
company: Microsoft
state: published
approved: 2026-11-29
order: 3
summary: "A tech columnist reports that updates may bring the app back after you uninstall it."
answers:
  - part: "Ask Copilot on the taskbar"
    devices: [windows]
    answer: "off"
    note: "A taskbar setting turns it off."
  - part: "Copilot app"
    devices: [windows]
    answer: hide
    note: "You can uninstall it."
  - part: "Copilot key"
    devices: [windows]
    answer: hide
    note: "You can make the key open Search or another app."
  - part: "Copilot in Edge"
    devices: [windows, mac]
    answer: hide
    note: "You can hide the Copilot button and turn off some Copilot features one at a time. No setting turns Copilot off in Edge."
criteria:
  - Lead with the steps that work on current Windows 11 releases. Say plainly which steps only remove the older Copilot sidebar.
sources:
  - url: "https://support.microsoft.com/en-us/windows/uninstall-or-remove-apps-and-programs-in-windows-4b55f974-2cc6-2d2b-d092-5905080eaf98"
    title: "Uninstall or remove apps and programs in Windows, Microsoft Support"
    quote: "Select Start > Settings > Apps > Installed apps . Find the app you want to remove, select More > Uninstall ."
    accessed: 2026-11-25
  - url: "https://support.microsoft.com/en-us/windows/uninstall-or-remove-apps-and-programs-in-windows-4b55f974-2cc6-2d2b-d092-5905080eaf98"
    title: "Uninstall or remove apps and programs in Windows, Microsoft Support"
    quote: "Select Start > All apps and search for the app in the list shown. Press and hold (or right-click) on the app, then select Uninstall ."
    accessed: 2026-11-25
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "Enterprise users can uninstall the Copilot app by going to Settings > Apps > Installed Apps . Select the three dots appearing on the right side of the app and select Uninstall from the dropdown list."
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://wtop.com/tech/2026/06/data-doctors-copilot-wont-leave-heres-what-to-do/"
    title: "Data Doctors: Copilot won't leave, here's what to do, WTOP News"
    quote: "The next step is uninstalling the Copilot app itself. Go to Settings, then Apps, and search for Copilot. When it appears, click the three-dot menu next to it and select Uninstall, just as you would with any other app you no longer want."
    accessed: 2026-11-25
    date: 2026-06-01
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "Open a Windows PowerShell window. You can do this by opening the Start menu, typing PowerShell , and selecting Windows PowerShell from the results."
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "$packageFullName = Get-AppxPackage -Name \"Microsoft.Copilot\" | Select-Object -ExpandProperty PackageFullName"
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "Remove-AppxPackage -Package $packageFullName"
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://support.microsoft.com/en-us/accessibility/windows/copilot/use-a-screen-reader-to-manage-copilot-settings-in-windows"
    title: "Use a screen reader to manage Copilot settings in Windows, Microsoft Support"
    quote: "Press Tab until you hear \"System,\" then press the Down arrowkey until you hear \"Personalization,\" and press Enter . Press Tab to move to the options, then use the Down arrow key until you hear \"Taskbar,\" and press Enter . Press Tab until you hear “Ask Copilot toggle button,” and then press Spacebar to turn it on."
    accessed: 2026-11-25
  - url: "https://support.microsoft.com/en-us/accessibility/windows/copilot/use-a-screen-reader-to-manage-copilot-settings-in-windows"
    title: "Use a screen reader to manage Copilot settings in Windows, Microsoft Support"
    quote: "If Copilot is turned on in Taskbar settings, it overrides the option selected in Customise Copilot key on keyboard ."
    accessed: 2026-11-25
  - url: "https://support.microsoft.com/en-us/accessibility/windows/copilot/use-a-screen-reader-to-manage-copilot-settings-in-windows"
    title: "Use a screen reader to manage Copilot settings in Windows, Microsoft Support"
    quote: "Press Tab until you hear \"Bluetooth & devices,\" and press Enter . Press Tab to move to the options, then use the Down arrow key until you hear \"Keyboard,\" and press Enter . Press Tab until you hear \"Customise Copilot key on keyboard,” and then press Enter to open the list. Use the Up or Down arrow key to move through the options like Search, Microsoft Copilot, Custom, and Copilot."
    accessed: 2026-11-25
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "they can select the app by going to Settings > Personalization > Text input , then selecting from the dropdown menu in the setting called Customize Copilot key on keyboard . This dropdown has options for: Search , Custom , or a currently mapped app if one is selected."
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://support.microsoft.com/en-us/windows/customize-the-taskbar-in-windows-0657a50f-0cc7-dbfd-ae6b-05020b195b07"
    title: "Customize the Taskbar in Windows, Microsoft Support"
    quote: "To unpin an app, right-click on the pinned icon on the taskbar, then select Unpin from taskbar"
    accessed: 2026-11-25
  - url: "https://wtop.com/tech/2026/06/data-doctors-copilot-wont-leave-heres-what-to-do/"
    title: "Data Doctors: Copilot won't leave, here's what to do, WTOP News"
    quote: "Simply right-click directly on the Copilot icon and select “Unpin from taskbar” — the same way you’d remove any other icon you don’t want there. This takes about five seconds and keeps Copilot from being one accidental click away, even if it doesn’t remove it from your system entirely."
    accessed: 2026-11-25
    date: 2026-06-01
  - url: "https://learn.microsoft.com/en-us/troubleshoot/microsoft-edge/experience/copilot-icon-missing-sidebar"
    title: "Troubleshoot Copilot icon not showing in Edge sidebar, Microsoft Learn"
    quote: "Open Microsoft Edge, and go to edge://settings/appearance/copilotAndSidebar . Under App specific settings , find and select Copilot . Make sure that the toggle for Show Copilot button on the toolbar is turned on."
    accessed: 2026-11-25
    date: 2026-03-12
  - url: "https://support.microsoft.com/en-us/windows/configure-startup-applications-in-windows-115a420a-0bff-4a6f-90e0-1934c844e473"
    title: "Configure Startup applications in Windows, Microsoft Support"
    quote: "Select Start > Settings > Apps > Startup."
    accessed: 2026-11-25
  - url: "https://support.microsoft.com/en-us/windows/configure-startup-applications-in-windows-115a420a-0bff-4a6f-90e0-1934c844e473"
    title: "Configure Startup applications in Windows, Microsoft Support"
    quote: "Set the toggle to Off to prevent the app from starting automatically."
    accessed: 2026-11-25
  - url: "https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-windowsai"
    title: "WindowsAI Policy CSP, Microsoft Learn"
    quote: "This policy is deprecated and may be removed in a future release."
    accessed: 2026-11-25
    date: 2026-10-14
  - url: "https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-windowsai"
    title: "WindowsAI Policy CSP, Microsoft Learn"
    quote: "The TurnOffWindowsCopilot policy isn't for the new Copilot experience that's in some Windows Insider builds and that will be gradually rolling out to Windows 11 and Windows 10 devices."
    accessed: 2026-11-25
    date: 2026-10-14
  - url: "https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-windowsai"
    title: "WindowsAI Policy CSP, Microsoft Learn"
    quote: "Friendly Name Turn off Windows Copilot Location User Configuration Path Windows Components > Windows Copilot Registry Key Name SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsCopilot Registry Value Name TurnOffWindowsCopilot"
    accessed: 2026-11-25
    date: 2026-10-14
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "pressing the Copilot key (or Win+C for users without a Copilot key) now opens a lightweight prompt box for quick access to Microsoft Copilot"
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://learn.microsoft.com/en-us/windows/client-management/manage-windows-copilot"
    title: "Updated Windows and Microsoft Copilot Chat experience, Microsoft Learn"
    quote: "AppLocker policy should be used instead of the Turn Off Windows Copilot legacy policy setting and its MDM equivalent, TurnOffWindowsCopilot . The policy is subject to near-term deprecation."
    accessed: 2026-11-25
    date: 2026-08-18
  - url: "https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-windowsai"
    title: "WindowsAI Policy CSP, Microsoft Learn"
    quote: "It will apply to devices/users that meet the below conditions: Microsoft 365 Copilot and Microsoft Copilot are both installed; the Microsoft Copilot app wasn't installed by the user; the Microsoft Copilot app wasn't launched in the last 28 days."
    accessed: 2026-11-25
    date: 2026-10-14
  - url: "https://learn.microsoft.com/en-us/windows/client-management/mdm/policy-csp-windowsai"
    title: "WindowsAI Policy CSP, Microsoft Learn"
    quote: "If this policy is enabled, the Microsoft Copilot app will be uninstalled. Users can still re-install if they choose to."
    accessed: 2026-11-25
    date: 2026-10-14
  - url: "https://wtop.com/tech/2026/06/data-doctors-copilot-wont-leave-heres-what-to-do/"
    title: "Data Doctors: Copilot won't leave, here's what to do, WTOP News"
    quote: "Copilot is woven into Windows at a deeper level than a typical application, so some traces will stay embedded even after uninstalling. Microsoft’s periodic Windows updates may also attempt to restore it, so it’s worth checking to see if it sneaks back in after every major update."
    accessed: 2026-11-25
    date: 2026-06-01
  - url: "https://webtrickz.com/turn-off-copilot-in-edge-browser/"
    title: "How to Turn Off Copilot in Microsoft Edge on Windows & Mac, WebTrickz"
    quote: "Right-click the Copilot icon in the top-right corner. Click Hide Copilot. Turn off the toggle next to “Show Copilot button in toolbar”. Alternatively, go to Settings > Copilot and AI and turn off Show Copilot button in toolbar."
    accessed: 2026-11-29
    date: 2026-07-24
  - url: "https://webtrickz.com/turn-off-copilot-in-edge-browser/"
    title: "How to Turn Off Copilot in Microsoft Edge on Windows & Mac, WebTrickz"
    quote: "Hiding the toolbar button doesn't disable Copilot Mode or any of its AI features."
    accessed: 2026-11-29
    date: 2026-07-24
  - url: "https://pureinfotech.com/disable-ai-feature-microsoft-edge-windows-11/"
    title: "How to disable every AI feature on Microsoft Edge for Windows 11, Pureinfotech"
    quote: "Click on Copilot and AI from the left pane. Turn off the “Show Copilot button in toolbar” toggle switch. Turn off the Copilot new tab page toggle switch. Turn off the “Allow Cowork to take actions on your behalf” toggle switch."
    accessed: 2026-11-29
    date: 2026-08-11
  - url: "https://learn.microsoft.com/en-us/deployedge/microsoft-edge-policies/microsoft365copilotchaticonenabled"
    title: "Microsoft Edge Browser Policy Documentation Microsoft365CopilotChatIconEnabled, Microsoft Learn"
    quote: "Otherwise, Copilot shows in the toolbar and users can enable or disable Copilot from showing by using the Show Copilot toggle in settings."
    accessed: 2026-11-29
    date: 2026-11-03
evaluation:
  - criterion: "Each step names the exact on-screen labels, and a source fetched in this run places each label where the step says it is. A vendor's own help page counts as current. A third-party source needs a date in the last 12 months. A step no source supports is marked unconfirmed in the body."
    result: unsure
    note: "Every label is placed by a Microsoft page, the June 2026 WTOP column or the July and August 2026 Edge guides, but the Edge guides (Copilot and AI, 'in toolbar') and Microsoft's March 2026 page (Appearance, 'on the toolbar') disagree on the Edge setting, the Edge labels on Mac are unconfirmed, Microsoft's two pages disagree on where the Copilot key setting lives, the Startup step is unconfirmed for Copilot, and Copilot inside the Settings app is unconfirmed."
  - criterion: "Steps that work come first. A step that only hides the feature says so."
    result: pass
    note: "Uninstalling comes first; the taskbar unpin and the Edge button steps each say they only hide Copilot."
  - criterion: "The body says what the reader cannot turn off."
    result: pass
    note: "The callout covers the older policy that misses the current app, reinstalls by updates as reported by WTOP, and the admin-only removal policy that users can undo."
  - criterion: "Every number and every claim about availability (platforms, regions, editions) has a source, and each is attributed to the right subject."
    result: unsure
    note: "The 28-day rule and policy conditions cite Microsoft, and the body makes no edition claim because Microsoft's policy page contradicts itself on Pro; but the screen-reader page placing Ask Copilot and the key setting sits in Microsoft 365 Copilot help, and Copilot inside the Settings app has no source."
  - criterion: "A non-technical reader can follow it. A technical step (registry, PowerShell, Group Policy) is marked as one."
    result: pass
    note: "Settings steps come first in plain words; the PowerShell section is marked technical in its heading, and the old Group Policy setting appears only in the callout."
  - criterion: "Plain, direct copy in the site voice (docs/mission-and-voice.md). No marketing words, no hype, no scolding."
    result: pass
    note: "Short, plain sentences with no hype words."
  - criterion: "Lead with the steps that work on current Windows 11 releases. Say plainly which steps only remove the older Copilot sidebar."
    result: pass
    note: "Uninstalling the current Copilot app leads, and the callout says the Turn off Windows Copilot policy and its registry value only cover the older Copilot in Windows sidebar, citing Microsoft's own note."
checked: 2026-11-29
---

Copilot on Windows 11 is a Microsoft app that sits on the taskbar and answers to the Copilot key (or Windows key + C). The Edge browser on Windows and Mac has its own Copilot button. You can uninstall the app, which is the closest thing to turning it off. The other entry points each need their own step.

### Windows 11: uninstall the Copilot app

1. Select **Start** > **Settings** > **Apps** > **Installed apps**.
2. Find Copilot in the list.
3. Select **More** (the three dots to its right), then **Uninstall**.

You can also select **Start** > **All apps**, right-click Copilot, and select **Uninstall**.

### Windows 11: remove the app with PowerShell (technical)

Microsoft gives this method to IT admins. Use it if the steps above don't work for you.

1. Open the **Start** menu, type `PowerShell`, and select **Windows PowerShell**.
2. Enter these two lines:

```powershell
$packageFullName = Get-AppxPackage -Name "Microsoft.Copilot" | Select-Object -ExpandProperty PackageFullName
Remove-AppxPackage -Package $packageFullName
```

### Windows 11: turn off Ask Copilot on the taskbar

1. Open **Settings** (Windows key + I).
2. Select **Personalization** > **Taskbar**.
3. If **Ask Copilot** is on, turn it off.

While this switch is on, it overrides your Copilot key choice below.

### Windows 11: change what the Copilot key does

1. Open **Settings** and select **Bluetooth & devices** > **Keyboard**. On some versions the setting is under **Personalization** > **Text input** instead.
2. Open the **Customize Copilot key on keyboard** list.
3. Choose **Search**, or choose **Custom** and pick another app.

### Windows 11: stop Copilot from starting when you sign in

If you keep the app, this keeps it from opening on its own. Whether Copilot shows in this list is unconfirmed: we found no source that says it does.

1. Select **Start** > **Settings** > **Apps** > **Startup**.
2. Set the toggle next to Copilot to **Off**.

### Windows 11: unpin Copilot from the taskbar

This only hides the button. Copilot stays installed.

1. Right-click the Copilot icon on the taskbar.
2. Select **Unpin from taskbar**.

### Microsoft Edge (Windows and Mac): hide the Copilot button

This only hides the button on the toolbar. No setting turns Copilot off in Edge.

1. Right-click the Copilot icon at the top right of Edge and select **Hide Copilot**.
2. Turn off **Show Copilot button in toolbar**.

You can also go to **Settings and more** (**...**) > **Settings** > **Copilot and AI** and turn off **Show Copilot button in toolbar**. On the same page you can turn off **Copilot new tab page** and **Allow Cowork to take actions on your behalf**. Microsoft's own help page gives another path: go to `edge://settings/appearance/copilotAndSidebar`, select **Copilot** under **App specific settings**, and turn off **Show Copilot button on the toolbar**. On Mac these labels are unconfirmed.

Copilot features inside the Windows Settings app are unconfirmed: we found no source on turning them off.

> **What doesn't work**
>
> The **Turn off Windows Copilot** Group Policy setting, and its `TurnOffWindowsCopilot` registry value, only cover the older Copilot sidebar. Microsoft says the policy "isn't for the new Copilot experience" and has deprecated it. Microsoft's newer removal policy is for IT admins, applies only when Microsoft 365 Copilot is also installed, the user didn't install the Copilot app, and the app hasn't been opened in 28 days, and users can reinstall the app afterward. A WTOP tech columnist writes that uninstalling leaves traces of Copilot in Windows and that updates may bring the app back, so check after each major update.
