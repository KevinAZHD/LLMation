using System.Net.Http.Json;
using ProductAgentApp.Models;

namespace ProductAgentApp.Services;

public sealed class AgentApiClient
{
    private readonly HttpClient _httpClient;

    public AgentApiClient(HttpClient httpClient)
    {
        _httpClient = httpClient;
    }

    public async Task<ChatResponse> SendMessageAsync(
        string message,
        string threadId,
        CancellationToken cancellationToken = default)
    {
        var request = new ChatRequest
        {
            Message = message,
            ThreadId = threadId
        };

        var response = await _httpClient.PostAsJsonAsync("/chat", request, cancellationToken);
        response.EnsureSuccessStatusCode();

        return await response.Content.ReadFromJsonAsync<ChatResponse>(cancellationToken)
            ?? new ChatResponse { Answer = "La API no devolvió contenido.", ThreadId = threadId };
    }
}
