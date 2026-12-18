import unittest
from threading import Event
from unittest.mock import patch
from experiments.agent_lab.lab import Lab, run

class AgentLabTests(unittest.TestCase):
    def test_roles_and_uncertainty(self):
        lab = Lab(authorized=True)
        result = run('native', lab)
        self.assertEqual(lab.state, 'completed')
        self.assertEqual([x['role'] for x in lab.trace], ['proposal', 'critic', 'synthesis'])
        self.assertIn(lab.trace[0]['output'], lab.trace[1]['output'])
        self.assertIn('desacuerdo', result)
        self.assertIn('incertidumbre', result)

    def test_fail_closed_and_limits(self):
        for lab in (Lab(), Lab(authorized=True, max_steps=1), Lab(authorized=True, provider=object())):
            with self.assertRaises(PermissionError): run('native', lab)
            self.assertEqual(lab.state, 'denied')
        lab = Lab(authorized=True)
        with patch('experiments.agent_lab.lab.check_policy', side_effect=PermissionError('quota')):
            with self.assertRaises(PermissionError): run('native', lab)
        self.assertEqual(lab.trace, [])

    def test_cancellation_and_errors(self):
        event = Event(); event.set()
        lab = Lab(cancel=event, authorized=True)
        with self.assertRaises(InterruptedError): run('native', lab)
        self.assertEqual(lab.state, 'cancelled')
        lab = Lab(authorized=True)
        with patch.object(lab.provider, 'inspect', side_effect=RuntimeError('offline')):
            with self.assertRaises(RuntimeError): run('native', lab)
        self.assertEqual(lab.state, 'failed')
