# Phishing Initiative FortiSOAR Connector

A FortiSOAR connector for integrating with the [Phishing Initiative API](https://phishing-initiative.eu) to perform URL reputation lookups. This connector has been validated and aligned with both the Phishing Initiative API documentation and FortiSOAR 7.6.4 requirements.

## Overview

The Phishing Initiative connector allows FortiSOAR to query the Phishing Initiative service to retrieve reputation information about URLs. The connector performs URL lookups and returns tag information indicating whether a URL is clean, suspicious, or malicious.

## Version

- **Connector Version**: 2.0.0
- **FortiSOAR Compatibility**: 7.6.4+
- **API Version**: v1

## Features

- **URL Reputation Lookup**: Query the Phishing Initiative API to get reputation information for any URL
- **Health Check**: Automatic configuration validation to ensure connectivity
- **SSL Verification**: Configurable SSL certificate verification
- **Error Handling**: Comprehensive error handling for network and API errors

## Configuration

### Required Fields

1. **Server URL** (`host`)
   - Description: The base URL of the Phishing Initiative server
   - Format: `phishing-initiative.eu` or `https://phishing-initiative.eu`
   - **Important**: Do NOT include `/api` or `/api/v1` in this field - the connector automatically appends `/api/v1/`
   - Example values:
     - `phishing-initiative.eu` ✓ (recommended)
     - `https://phishing-initiative.eu` ✓
     - `https://phishing-initiative.eu/api/v1` ✗ (incorrect - will cause errors)

2. **API Key** (`api_key`)
   - Description: Your Phishing Initiative API token for authentication
   - Format: Token string (no spaces before or after)
   - Required: Yes
   - Visibility: Hidden (password field)

3. **Verify SSL** (`verify`)
   - Description: Enable/disable SSL certificate verification
   - Type: Checkbox (Boolean)
   - Default: True (enabled)
   - Recommended: Keep enabled for production

### Configuration Example

```
Server URL: phishing-initiative.eu
API Key: a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456
Verify SSL: ✓ (checked)
```

## Operations

### url_reputation

Retrieves reputation information for a specified URL from the Phishing Initiative API.

**Parameters:**
- `url` (required, text): The full URL to check (must include scheme, e.g., `https://example.com`)

**Output Schema:**
```json
{
  "url": "https://example.com",
  "tag": 2,
  "tag_label": "clean"
}
```

**Tag Values:**
- `tag: 2` = `tag_label: "clean"`
- Other tag values indicate suspicious or malicious URLs

**Example Usage:**
- Input URL: `https://test.com`
- Returns: `{"url": "https://test.com", "tag": 2, "tag_label": "clean"}`

## Changes Made

This section documents all changes made to align the connector with the Phishing Initiative API and FortiSOAR 7.6.4 requirements.

### 1. URL Scheme Validation

**Issue**: Connector would fail with "Invalid URL '...': No scheme supplied" errors when the Server URL didn't include `http://` or `https://`.

**Fix**: Added automatic scheme detection and insertion in `operations.py`:
```python
if self.hostname and not self.hostname.startswith(('http://', 'https://')):
    self.hostname = 'https://{}'.format(self.hostname)
```

**Location**: `operations.py`, `phishingInitiative.__init__()` method

### 2. API Request Method and Parameters

**Issue**: Initial implementation used incorrect HTTP method or parameter format, causing 405 (Method Not Allowed) and 400 (Bad Request) errors.

**Fix**: Aligned the connector with the Phishing Initiative API requirements:
- Uses `GET` method (not POST)
- URL parameter passed as query string: `/api/v1/urls/lookup/?url=<URL>`
- Minimal headers: Only `Authorization: Token <key>` header (no `Content-Type` for GET requests)

**Location**: `operations.py`, `url_reputation()` and `_check_health()` functions

**Before**:
```python
# Incorrect: POST with JSON body
return obj.make_rest_call(endpoint, 'POST', data=json.dumps({"url": params.get('url')}))
```

**After**:
```python
# Correct: GET with query parameter in URL
endpoint = "urls/lookup/?url={}".format(params.get('url'))
return obj.make_rest_call(endpoint, 'GET')
```

### 3. Request Headers Optimization

**Issue**: Sending `Content-Type: application/json` header on GET requests was unnecessary and could cause API issues.

**Fix**: Modified `make_rest_call()` to only include `Content-Type` header when request body is present:
```python
headers = {"Authorization": "Token {}".format(self.api_key)}
if data is not None:
    headers['Content-Type'] = 'application/json'
```

**Location**: `operations.py`, `phishingInitiative.make_rest_call()` method

### 4. Endpoint URL Construction

**Issue**: Query parameters were being passed separately, which could lead to encoding or formatting issues.

**Fix**: Construct the full endpoint URL with query parameters inline to match the exact format required by the API:
```python
endpoint = "urls/lookup/?url={}".format(params.get('url'))
```

**Location**: `operations.py`, `url_reputation()` and `_check_health()` functions

### 5. Health Check Alignment

**Issue**: Health check endpoint needed to match the exact API format used by the working curl command.

**Fix**: Updated health check to use the same URL construction pattern:
```python
endpoint = "urls/lookup/?url=https://test.com"
obj.make_rest_call(endpoint, 'GET')
```

**Location**: `operations.py`, `_check_health()` function

## API Alignment

The connector has been validated against:

1. **Phishing Initiative API Documentation**
   - Endpoint: `GET /api/v1/urls/lookup/?url=<URL>`
   - Authentication: `Authorization: Token <api_key>` header
   - Reference: [Phishing Initiative API Docs](https://phishing-initiative.eu/api/doc/)
   - Reference Implementation: [PyEUPI GitHub Repository](https://github.com/CIRCL/PyEUPI/tree/main/pyeupi)

2. **FortiSOAR 7.6.4 Requirements**
   - Connector structure and inheritance
   - Operation definitions in `info.json`
   - Playbook integration format
   - Error handling and logging standards

## Testing

### Manual API Test (curl)

Before configuring the connector, you can test your API credentials with curl:

```bash
curl -v \
  -H "Authorization: Token YOUR_API_KEY_HERE" \
  "https://phishing-initiative.eu/api/v1/urls/lookup/?url=https://test.com"
```

Expected successful response:
```json
[{"url": "https://test.com", "tag": 2, "tag_label": "clean"}]
```

### Connector Health Check

1. Navigate to FortiSOAR Connector Configuration
2. Configure the Phishing Initiative connector with:
   - Server URL: `phishing-initiative.eu`
   - API Key: Your token
   - Verify SSL: Enabled
3. Click "Check Health"
4. Should return: Success ✓

### Playbook Testing

The included playbook "Get URL Reputation" can be used to test the connector:
- Playbook location: `playbooks/playbooks.json`
- Sample URL used: `https://rghost.net`

## Troubleshooting

### Common Issues

#### 1. "Invalid URL: No scheme supplied"
- **Cause**: Server URL missing `http://` or `https://`
- **Solution**: Enter `phishing-initiative.eu` or `https://phishing-initiative.eu` (without `/api`)
- **Status**: Fixed in current version (automatic scheme detection)

#### 2. "405 Method Not Allowed"
- **Cause**: Wrong HTTP method (POST instead of GET)
- **Solution**: Ensure using GET method with query parameters
- **Status**: Fixed in current version

#### 3. "400 Bad Request"
- **Cause**: Incorrect endpoint format or missing authentication
- **Solutions**:
  - Verify Server URL is exactly `phishing-initiative.eu` (no trailing paths)
  - Ensure API Key is correct and has no leading/trailing spaces
  - Test with curl first to validate credentials
- **Status**: Fixed in current version

#### 4. "SSL certificate validation failed"
- **Cause**: SSL certificate issues or incorrect Verify SSL setting
- **Solution**: Verify SSL certificates are up to date, or temporarily disable Verify SSL for testing

### Debug Steps

1. **Test API Credentials**:
   ```bash
   curl -H "Authorization: Token YOUR_KEY" \
     "https://phishing-initiative.eu/api/v1/urls/lookup/?url=https://test.com"
   ```

2. **Check Connector Configuration**:
   - Server URL must NOT include `/api` or `/api/v1`
   - API Key must match exactly what works in curl
   - Verify SSL should be enabled unless you have certificate issues

3. **Review FortiSOAR Logs**:
   - Check connector execution logs for detailed error messages
   - Look for URL construction issues or authentication failures

## File Structure

```
phishing-initiative/
├── connector.py          # FortiSOAR connector class definition
├── operations.py         # API operations and request handling
├── info.json            # Connector metadata and configuration
├── playbooks/
│   └── playbooks.json   # Sample playbook definitions
├── images/
│   ├── large.png        # Connector large icon
│   ├── small.png        # Connector small icon
│   └── playbooks.png    # Playbook collection icon
└── README.md            # This file
```

## Dependencies

- Python `requests` library
- FortiSOAR connector framework (`connectors.core.connector`)
- Python 3.x (as required by FortiSOAR)

## Support

- **Phishing Initiative API Documentation**: https://phishing-initiative.eu/api/doc/
- **PyEUPI Reference Implementation**: https://github.com/CIRCL/PyEUPI
- **FortiSOAR Documentation**: https://docs.fortinet.com/document/fortisoar/

## License

This connector is provided as-is for use with FortiSOAR and the Phishing Initiative service.

## Changelog

### Version 2.0.0

**All Changes Made:**
- ✅ Added automatic URL scheme detection and insertion
- ✅ Fixed API request method (GET instead of POST)
- ✅ Corrected endpoint URL construction with inline query parameters
- ✅ Optimized request headers (removed unnecessary Content-Type for GET)
- ✅ Aligned health check with API requirements
- ✅ Validated against Phishing Initiative API documentation
- ✅ Tested with working curl command format
- ✅ Ensured FortiSOAR 7.6.4 compatibility

---

**Last Updated**: December 2025  
**Validated Against**: Phishing Initiative API v1, FortiSOAR 7.6.4
