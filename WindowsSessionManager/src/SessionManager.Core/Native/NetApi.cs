using System.Runtime.InteropServices;

namespace SessionManager.Core.Native;

public static class NetApi
{
    [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
    public static extern uint NetUserGetInfo(
        string serverName,
        string userName,
        uint level,
        out IntPtr bufPtr);

    [DllImport("netapi32.dll")]
    public static extern uint NetApiBufferFree(IntPtr buffer);
}
