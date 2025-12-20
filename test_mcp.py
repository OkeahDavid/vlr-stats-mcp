"""Test script to verify MCP server responds correctly."""
import subprocess
import json
import sys

# Test the MCP server
proc = subprocess.Popen(
    ["/home/okeahda/projects/vlr-stats-mcp/.venv/bin/python", 
     "/home/okeahda/projects/vlr-stats-mcp/src/vlr_mcp.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True
)

# Send initialize request
init_request = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "test-client",
            "version": "1.0.0"
        }
    }
}

try:
    # Send request
    proc.stdin.write(json.dumps(init_request) + "\n")
    proc.stdin.flush()
    
    # Read response
    response = proc.stdout.readline()
    print("Response received:", response[:200] if response else "No response")
    
    if response:
        data = json.loads(response)
        if "result" in data:
            print("✓ MCP server initialized successfully")
            if "capabilities" in data["result"]:
                print("✓ Server capabilities:", json.dumps(data["result"]["capabilities"], indent=2))
        else:
            print("✗ Error in response:", data)
    else:
        stderr = proc.stderr.read()
        print("✗ No response. Stderr:", stderr)
        
except Exception as e:
    print(f"✗ Error: {e}")
finally:
    proc.terminate()
    proc.wait()
