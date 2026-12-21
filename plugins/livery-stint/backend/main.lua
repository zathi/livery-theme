-- livery stint: the backend only shows the notification, with whatever the
-- system has. Linux: notify-send, the freedesktop D-Bus call through gdbus,
-- or zenity, which the Steam runtime carries (Millennium's backends run
-- inside Steam's container, where the first two are often missing).
-- macOS: osascript. Windows: a toast from PowerShell's own WinRT
-- types, no module to install. The frontend decides when.
local logger = require("logger")
local millennium = require("millennium")

local function system()
  if package.config:sub(1, 1) == "\\" then return "windows" end
  local p = io.popen("uname -s 2>/dev/null")
  local name = p and p:read("*l") or ""
  if p then p:close() end
  if name == "Darwin" then return "macos" end
  return "linux"
end

local OS = system()

-- the words come from the frontend; keep them to plain text, so they can
-- sit inside a shell, AppleScript or PowerShell string
local function clean(text)
  return (tostring(text or ""):gsub("[^%w%s%.,:;!%?%-]", ""):sub(1, 120))
end

local function sh(text) return "'" .. text:gsub("'", "") .. "'" end

function Notify(text)
  local t = clean(text)
  local ok, err = pcall(function()
    if OS == "linux" then
      os.execute("(command -v notify-send >/dev/null 2>&1 && notify-send --app-name=Steam " .. sh(t)
        .. " || gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications"
        .. " --method org.freedesktop.Notifications.Notify Steam 0 '' " .. sh(t) .. " '' '[]' '{}' 5000"
        .. " || timeout 10 zenity --notification --text=" .. sh(t) .. ") >/dev/null 2>&1 &")
    elseif OS == "macos" then
      os.execute("osascript -e 'display notification \"" .. t .. "\" with title \"Steam\"' >/dev/null 2>&1 &")
    else
      local ps = "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null;"
        .. "$x = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
        .. "$n = $x.GetElementsByTagName('text');"
        .. "$n.Item(0).AppendChild($x.CreateTextNode('Steam')) > $null;"
        .. "$n.Item(1).AppendChild($x.CreateTextNode('" .. t .. "')) > $null;"
        .. "$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
        .. "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))"
      os.execute('start "" /b powershell -NoProfile -WindowStyle Hidden -Command "' .. ps .. '"')
    end
  end)
  if not ok then logger:error("livery-stint: " .. tostring(err)); return "error" end
  return "ok"
end

local function on_load()
  logger:info("livery-stint loaded on " .. OS)
  millennium.ready()
end

local function on_frontend_loaded() end
local function on_unload() end

return { on_load = on_load, on_frontend_loaded = on_frontend_loaded, on_unload = on_unload }
