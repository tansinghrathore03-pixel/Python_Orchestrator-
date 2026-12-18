namespace SessionManager.Core;

public sealed class WsmConfiguration
{
    public string ApplicationName { get; set; } = "WindowsSessionManager";
    public string ProfileName { get; set; } = "DefaultWorker";
    public AccountOptions Account { get; set; } = new();
    public RdpOptions Rdp { get; set; } = new();
    public SessionOptions Session { get; set; } = new();
    public LoggingOptions Logging { get; set; } = new();
}

public sealed class AccountOptions
{
    public string Username { get; set; } = "svc_python_bot";
    public string Domain { get; set; } = ".";
}

public sealed class RdpOptions
{
    public string Host { get; set; } = "127.0.0.2";
    public int Port { get; set; } = 3389;
    public bool MaintainConnection { get; set; } = true;
    public string Client { get; set; } = "mstsc";
}

public sealed class SessionOptions
{
    public bool ReuseExisting { get; set; } = true;
    public bool AutomaticRecovery { get; set; } = true;
    public int MaxRetryAttempts { get; set; } = 5;
    public int RetryIntervalSeconds { get; set; } = 15;
}

public sealed class LoggingOptions
{
    public string Level { get; set; } = "Information";
    public bool EnableWindowsEventLog { get; set; } = true;
}
