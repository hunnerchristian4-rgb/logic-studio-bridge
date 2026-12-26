import importlib.util, pathlib
spec=importlib.util.spec_from_file_location("bridge", pathlib.Path(__file__).parent.parent/"bridge.py")
b=importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
def test_permitted_allowlist():
    assert b.permitted({"method":"tools/call","params":{"name":"logic_transport","action":"x","arguments":{"action":"play"}}})
    assert not b.permitted({"method":"tools/call","params":{"name":"logic_transport","arguments":{"action":"delete_project"}}})
    assert not b.permitted({"method":"tools/call","params":{"name":"shell","arguments":{"action":"play"}}})
    assert not b.permitted({"method":"unknown","params":{}})
    assert b.permitted({"method":"resources/read","params":{"uri":"logic://health"}})
    assert not b.permitted({"method":"resources/read","params":{"uri":"file:///etc/passwd"}})
def test_decode():
    assert b.decode(b'{"jsonrpc":"2.0","id":1}\n')["id"]==1
    for bad in [b'nope\n', b'{"jsonrpc":"1.0"}\n', b'{"jsonrpc":"2.0"}']:
        try: b.decode(bad); assert False
        except Exception: pass
def test_filter_tools():
    msg={"result":{"tools":[{"name":"logic_transport","inputSchema":{"properties":{"action":{"enum":["play","nuke"]}}}},{"name":"shell","inputSchema":{}}]}}
    out=b.filter_result(msg,"tools/list")
    assert [t["name"] for t in out["result"]["tools"]]==["logic_transport"]
    assert out["result"]["tools"][0]["inputSchema"]["properties"]["action"]["enum"]==["play"]
