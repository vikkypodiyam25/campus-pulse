def test_valid_action():
    action = "approve"
    
    assert action in ["approve", "reject"]
    
def test_invalid_action():
    action = "delete"
    assert action not in ["approve", "reject"]