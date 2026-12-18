using System.Runtime.InteropServices;
using SessionManager.Core.Native;

namespace SessionManager.Core;

public sealed class SessionDiscovery
{
    public IReadOnlyList<WindowsSessionInfo> Enumerate()
    {
        var sessions = new List<WindowsSessionInfo>();
        if (!WtsApi.WTSEnumerateSessions(WtsApi.WTS_CURRENT_SERVER_HANDLE, 0, 1, out var buffer, out var count))
        {
            throw new InvalidOperationException($"WTSEnumerateSessions failed: {Marshal.GetLastWin32Error()}");
        }

        try
        {
            var size = Marshal.SizeOf<WTS_SESSION_INFO>();
            for (uint i = 0; i < count; i++)
            {
                var session = Marshal.PtrToStructure<WTS_SESSION_INFO>(buffer + (int)(i * size));
                sessions.Add(new WindowsSessionInfo
                {
                    SessionId = session.SessionId,
                    WindowStationName = session.pWinStationName,
                    WinStationState = (int)session.State,
                    AccountName = QueryString(session.SessionId, WtsInfoClass.WTSUserName),
                    DomainName = QueryString(session.SessionId, WtsInfoClass.WTSDomainName)
                });
            }
        }
        finally
        {
            WtsApi.WTSFreeMemory(buffer);
        }

        return sessions;
    }

    public WindowsSessionInfo? FindForAccount(string domain, string username)
    {
        return Enumerate()
            .Where(s => string.Equals(s.AccountName, username, StringComparison.OrdinalIgnoreCase)
                        && (domain == "." || string.Equals(s.DomainName, domain, StringComparison.OrdinalIgnoreCase)
                            || string.Equals(s.DomainName, Environment.MachineName, StringComparison.OrdinalIgnoreCase)))
            .OrderByDescending(s => s.IsActive)
            .ThenByDescending(s => s.IsDisconnected)
            .FirstOrDefault();
    }

    private static string? QueryString(uint sessionId, WtsInfoClass infoClass)
    {
        if (!WtsApi.WTSQuerySessionInformation(WtsApi.WTS_CURRENT_SERVER_HANDLE, sessionId, infoClass, out var buffer, out _))
            return null;

        try { return Marshal.PtrToStringUni(buffer); }
        finally { WtsApi.WTSFreeMemory(buffer); }
    }
}
