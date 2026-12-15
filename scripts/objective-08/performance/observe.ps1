# Measurements and window placement are restricted to a test host and its observed descendants.
# The regular native sampler remains authoritative for commit, CPU and private resident bytes.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

public static class DarsObservation {
    [StructLayout(LayoutKind.Sequential)] struct Rect { public int L, T, R, B; }
    [StructLayout(LayoutKind.Sequential)] struct Io {
        public ulong ReadOps, WriteOps, OtherOps, ReadBytes, WriteBytes, OtherBytes;
    }
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd, out int pid);
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr hwnd, int mode);
    [DllImport("user32.dll")] static extern bool PostMessageW(IntPtr hwnd, uint msg, UIntPtr w, IntPtr l);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr hwnd);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    static readonly System.Collections.Generic.Dictionary<int, IntPtr> windows = new System.Collections.Generic.Dictionary<int, IntPtr>();
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd, IntPtr after, int x, int y, int w, int h, uint flags);
    [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr hwnd, out Rect area);
    [DllImport("user32.dll")] static extern bool SystemParametersInfo(uint action, uint param, out Rect area, uint flags);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr mode);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr hwnd);
    [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool K32QueryWorkingSet(IntPtr h, [Out] ulong[] buf, uint len);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool GetProcessIoCounters(IntPtr h, out Io data);

    // Diagonal offsets leave an exposed corner for each cohort window. Never change unrelated windows.
    public static object Place(int owner, IntPtr hwnd, int index, int count) {
        int pid;
        if (GetWindowThreadProcessId(hwnd, out pid) == 0 || pid != owner ||
            count < 1 || index < 0 || index >= count) throw new InvalidOperationException("No matching test window");
        windows[owner] = hwnd;
        IntPtr old = SetThreadDpiAwarenessContext(new IntPtr(-4));
        try {
            Rect area;
            if (!SystemParametersInfo(48, 0, out area, 0)) throw new InvalidOperationException("No work area");
            double scale = GetDpiForWindow(hwnd) / 96.0;
            int width = Math.Min((int)(880*scale), area.R-area.L-120);
            int height = Math.Min((int)(710*scale), area.B-area.T-120);
            int dx = (area.R-area.L-width) / Math.Max(count-1,1);
            int dy = (area.B-area.T-height) / Math.Max(count-1,1);
            if (!SetWindowPos(hwnd, IntPtr.Zero, area.L+index*dx, area.T+index*dy, width,height,20))
                throw new InvalidOperationException("Could not place test window");
            Rect actual;
            if (!GetWindowRect(hwnd,out actual)) throw new InvalidOperationException("Missing window bounds");
            return new { width=actual.R-actual.L, height=actual.B-actual.T, scale, dx, dy };
        } finally { SetThreadDpiAwarenessContext(old); }
    }

    // Keep each original handle across minimization. A transient secondary window is not the test window.
    public static object Change(int owner, string action) {
        IntPtr hwnd;
        int pid;
        if (!windows.TryGetValue(owner, out hwnd) || GetWindowThreadProcessId(hwnd, out pid) == 0 || pid != owner)
            throw new InvalidOperationException("Missing test window");
        if (action == "close") {
            if (!PostMessageW(hwnd, 0x0010, UIntPtr.Zero, IntPtr.Zero)) throw new InvalidOperationException("Close failed");
            windows.Remove(owner);
            return new { state="closing" };
        }
        if (action == "window") return new {
            state=IsIconic(hwnd) ? "minimized" : IsWindowVisible(hwnd) ? "visible" : "hidden",
            foreground=GetForegroundWindow() == hwnd
        };
        bool minimize = action == "minimize";
        if (minimize != IsIconic(hwnd) && !ShowWindowAsync(hwnd, minimize ? 7 : 4))
            throw new InvalidOperationException("Window transition failed");
        for (int i=0; i<100 && IsIconic(hwnd) != minimize; i++) System.Threading.Thread.Sleep(20);
        if (IsIconic(hwnd) != minimize) throw new InvalidOperationException("Window transition timeout");
        return new { state=IsIconic(hwnd) ? "minimized" : IsWindowVisible(hwnd) ? "visible" : "hidden" };
    }

    // QueryWorkingSet only returns page metadata. Do not retain virtual addresses or read page contents.
    // PSAPI_WORKING_SET_BLOCK exposes a three-bit sharing count. Seven is a censored value.
    public static object Inspect(int pid, bool pages) {
        IntPtr h = OpenProcess(pages ? 0x0410u : 0x1000u, false, pid);
        if (h == IntPtr.Zero) return new { unavailable=Marshal.GetLastWin32Error() };
        try {
            Io io;
            object counts=GetProcessIoCounters(h, out io) ? (object)new { read=io.ReadBytes, write=io.WriteBytes } : null;
            if (!pages) return new { io=counts };
            ulong[] buffer=new ulong[16384];
            while (!K32QueryWorkingSet(h,buffer,(uint)buffer.Length*8)) {
                int error = Marshal.GetLastWin32Error();
                if (error!=24 || buffer[0]>4000000 || buffer.Length>4000000) return new { io=counts, unavailable=error };
                buffer=new ulong[Math.Max((int)buffer[0]+4096,buffer.Length*2)];
            }
            long[] shared=new long[8];
            long privatePages=0;
            for (int i=1; i<=(int)buffer[0]; i++) {
                if ((buffer[i]&256)==0) privatePages++;
                else shared[(buffer[i]>>5)&7]++;
            }
            return new { io=counts, pageSize=Environment.SystemPageSize, privatePages, shared };
        } finally { CloseHandle(h); }
    }
}
"@

[Console]::Out.WriteLine('{"ready":true}')
while ($null -ne ($line = [Console]::In.ReadLine())) {
    $request = $line | ConvertFrom-Json
    try {
        $hostProcess = Get-Process -Id ([int]$request.pid)
        if ($hostProcess.ProcessName -ne 'dars-desktop') { throw 'Expected a test DARS host' }
        if ($request.action -eq 'place') {
            $result = [DarsObservation]::Place($hostProcess.Id,$hostProcess.MainWindowHandle,$request.index,$request.count)
        } elseif ($request.action -in @('close','minimize','restore','window')) {
            $result = [DarsObservation]::Change($hostProcess.Id,$request.action)
        } elseif ($request.action -eq 'inspect') {
            $items = @()
            foreach ($item in $request.ids) {
                $proc = Get-Process -Id $item -ErrorAction SilentlyContinue
                if (-not $proc -or ($proc.Id -ne $hostProcess.Id -and $proc.ProcessName -ne 'msedgewebview2')) { continue }
                $role = if ($item -eq $hostProcess.Id) { 'host' } else { 'auxiliary' }
                if ($request.roles -and $role -eq 'auxiliary') {
                    $argsText = (Get-CimInstance Win32_Process -Filter "ProcessId = $item" -ErrorAction SilentlyContinue)
                    if ($null -ne $argsText -and $argsText.CommandLine -match '(?:^| )--type=(renderer|gpu-process|utility|crashpad-handler)(?: |$)') {
                        $role=$Matches[1]
                    } elseif ($null -ne $argsText -and $argsText.CommandLine) { $role = 'browser' }
                }
                $items += @{ pid=$item; role=$role; metrics=[DarsObservation]::Inspect($proc.Id,$request.pages) }
            }
            $result = @{ items=$items }
        } else { throw 'Unknown measurement request' }
        [Console]::Out.WriteLine((@{id=$request.id;result=$result}|ConvertTo-Json -Depth 8 -Compress))
    } catch {
        [Console]::Out.WriteLine((@{id=$request.id;error=$_.Exception.GetBaseException().Message}|ConvertTo-Json -Depth 5 -Compress))
    }
}
