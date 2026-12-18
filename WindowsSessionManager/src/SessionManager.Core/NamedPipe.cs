using System.IO.Pipes;
using System.Text;
using System.Text.Json;

namespace SessionManager.Core;

public sealed class WsmNamedPipeClient
{
    public async Task SendAsync(string pipeName, object message, CancellationToken cancellationToken)
    {
        await using var pipe = new NamedPipeClientStream(".", pipeName, PipeDirection.Out);
        await pipe.ConnectAsync(cancellationToken);
        await JsonSerializer.SerializeAsync(pipe, message, message.GetType(), cancellationToken: cancellationToken);
    }
}

public sealed class WsmNamedPipeServer
{
    public async Task RunAsync(string pipeName, Func<SessionStatus, Task> handler, CancellationToken cancellationToken)
    {
        while (!cancellationToken.IsCancellationRequested)
        {
            await using var pipe = new NamedPipeServerStream(pipeName, PipeDirection.In, 1, PipeTransmissionMode.Byte, PipeOptions.Asynchronous);
            await pipe.WaitForConnectionAsync(cancellationToken);
            var status = await JsonSerializer.DeserializeAsync<SessionStatus>(pipe, cancellationToken: cancellationToken);
            if (status is not null) await handler(status);
        }
    }
}
