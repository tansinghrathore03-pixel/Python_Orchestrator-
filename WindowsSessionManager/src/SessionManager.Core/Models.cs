namespace SessionManager.Core;

public enum WsmSessionState
{
    Stopped,
    Starting,
    Connecting,
    Authenticating,
    Active,
    Disconnected,
    Reconnecting,
    Degraded,
    Failed
}

public sealed record SessionStatus
{
    public WsmSessionState State { get; init; }
    public uint? SessionId { get; init; }
    public string? Account { get; init; }
    public string? WindowStation { get; init; }
    public bool RdpClientRunning { get; init; }
    public string? LastError { get; init; }
    public DateTimeOffset? UpdatedAt { get; init; }
}

public sealed record WindowsSessionInfo
{
    public uint SessionId { get; init; }
    public string? AccountName { get; init; }
    public string? DomainName { get; init; }
    public int WinStationState { get; init; }
    public string? WindowStationName { get; init; }
    public bool IsActive => WinStationState == 0;
    public bool IsDisconnected => WinStationState == 4;
}
