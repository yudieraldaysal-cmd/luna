import unittest

from luna.domain.actions import ActionId, ActionRequest
from luna.domain.capabilities import REGISTRY, RiskLevel, validate
from luna.domain.permissions import Decision, PermissionGate


class CatalogTest(unittest.TestCase):

    def test_every_action_has_a_spec(self) -> None:
        for action_id in ActionId:
            self.assertIsNotNone(REGISTRY.get(action_id), action_id)

    def test_specs_declare_a_sane_risk(self) -> None:
        for spec in REGISTRY.all():
            self.assertIn(spec.risk, set(RiskLevel))
            self.assertTrue(spec.label)


class ValidationTest(unittest.TestCase):

    def test_valid_url_passes(self) -> None:
        _spec, error = validate(ActionRequest(ActionId.OPEN_URL, ("https://example.com",)))
        self.assertIsNone(error)

    def test_non_http_url_is_rejected(self) -> None:
        _spec, error = validate(ActionRequest(ActionId.OPEN_URL, ("file:///etc/passwd",)))
        self.assertIsNotNone(error)

    def test_too_long_param_is_rejected(self) -> None:
        _spec, error = validate(ActionRequest(ActionId.OPEN_TERMINAL, ("x" * 500,)))
        self.assertIsNotNone(error)

    def test_webapp_name_is_validated(self) -> None:
        _spec, error = validate(ActionRequest(ActionId.OPEN_WEBAPP, ("youtube",)))
        self.assertIsNone(error)

    def test_missing_required_param_is_rejected(self) -> None:
        _spec, error = validate(ActionRequest(ActionId.OPEN_WEBAPP))
        self.assertIsNotNone(error)


class PermissionGateTest(unittest.TestCase):

    def test_read_and_launch_are_allowed(self) -> None:
        gate = PermissionGate()
        self.assertIs(
            gate.check(ActionRequest(ActionId.SYSTEM_ACTIVITY)).decision, Decision.ALLOW
        )
        self.assertIs(
            gate.check(ActionRequest(ActionId.OPEN_BROWSER)).decision, Decision.ALLOW
        )

    def test_explicitly_denied_capability_is_blocked(self) -> None:
        gate = PermissionGate(denied=frozenset({ActionId.OPEN_BROWSER}))
        result = gate.check(ActionRequest(ActionId.OPEN_BROWSER))
        self.assertIs(result.decision, Decision.DENY)
        self.assertFalse(result.allowed)


if __name__ == "__main__":
    unittest.main()
