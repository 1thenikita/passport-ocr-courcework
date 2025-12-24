using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text.Json.Serialization;

namespace PassportOcrMudBlazor.Services;

public class OcrApiClient
{
    private readonly IHttpClientFactory _factory;

    public OcrApiClient(IHttpClientFactory factory)
    {
        _factory = factory;
    }

    public async Task<OcrResponse?> UploadAsync(Stream fileStream, string fileName, CancellationToken cancellationToken = default)
    {
        var client = _factory.CreateClient("ocr");
        using var content = new MultipartFormDataContent();
        var fileContent = new StreamContent(fileStream);
        fileContent.Headers.ContentType = new MediaTypeHeaderValue("image/jpeg");
        content.Add(fileContent, "file", fileName);
        var response = await client.PostAsync("ocr/", content, cancellationToken);
        response.EnsureSuccessStatusCode();
        return await response.Content.ReadFromJsonAsync<OcrResponse>(cancellationToken: cancellationToken);
    }

    public async Task<OcrResponse?> GetResultAsync(string id, CancellationToken cancellationToken = default)
    {
        var client = _factory.CreateClient("ocr");
        return await client.GetFromJsonAsync<OcrResponse>($"ocr/{id}", cancellationToken);
    }
}

public record OcrResponse(
    [property: JsonPropertyName("result_id")] string ResultId,
    [property: JsonPropertyName("data")] OcrResult Data
);

public record OcrResult(
    [property: JsonPropertyName("fields")] PassportFields Fields,
    [property: JsonPropertyName("metadata")] Metadata Metadata,
    [property: JsonPropertyName("raw_text")] string RawText
);

public record PassportFields(
    [property: JsonPropertyName("full_name")] string FullName,
    [property: JsonPropertyName("birth_date")] string BirthDate,
    [property: JsonPropertyName("passport_series")] string PassportSeries,
    [property: JsonPropertyName("passport_number")] string PassportNumber,
    [property: JsonPropertyName("issue_date")] string IssueDate,
    [property: JsonPropertyName("issued_by")] string IssuedBy,
    [property: JsonPropertyName("department_code")] string DepartmentCode,
    [property: JsonPropertyName("registration_address")] string RegistrationAddress,
    [property: JsonPropertyName("gender")] string? Gender
);

public record Metadata(
    [property: JsonPropertyName("engine")] string Engine,
    [property: JsonPropertyName("confidence")] double Confidence,
    [property: JsonPropertyName("processing_ms")] int ProcessingMs
);

