using SessionManager.Core;

namespace SessionManager.Tests;

public class ConfigurationTests
{
    [Fact]
    public void DefaultsUseLocalLoopbackEndpoint()
    {
        var configuration = new WsmConfiguration();

        Assert.Equal("127.0.0.2", configuration.Rdp.Host);
        Assert.Equal(3389, configuration.Rdp.Port);
        Assert.True(configuration.Session.ReuseExisting);
        Assert.True(configuration.Session.AutomaticRecovery);
    }

    [Fact]
    public void StatusReportsSessionStateAndIdentity()
    {
        var status = new SessionStatus
        {
            State = WsmSessionState.Active,
            SessionId = 42,
            Account = "MACHINE\\svc_python_bot",
            RdpClientRunning = true,
            UpdatedAt = DateTimeOffset.Now
        };

        Assert.Equal(WsmSessionState.Active, status.State);
        Assert.Equal<uint>(42, status.SessionId!.Value);
        Assert.True(status.RdpClientRunning);
    }
}
