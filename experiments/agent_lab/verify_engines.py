"""Comprobación de contrato común; ejecutar en cada entorno aislado."""
import sys
from threading import Event
from unittest.mock import patch
from experiments.agent_lab.lab import Lab, run

engine = sys.argv[1]
lab = Lab(authorized=True)
result = run(engine, lab)
assert lab.state == 'completed' and len(lab.trace) == 3
assert 'incertidumbre' in result and 'desacuerdo' in result
for lab in [Lab(), Lab(authorized=True, max_steps=1), Lab(authorized=True, provider=object())]:
    try: run(engine, lab)
    except PermissionError: pass
    else: raise AssertionError('Se esperaba denegación')
    assert lab.state == 'denied'
event = Event(); event.set(); lab = Lab(cancel=event, authorized=True)
try: run(engine, lab)
except InterruptedError: pass
else: raise AssertionError('Se esperaba cancelación')
assert lab.state == 'cancelled'
lab = Lab(authorized=True)
original_step = lab.step
def cancel_after_first(role, previous):
    value = original_step(role, previous)
    lab.cancel.set()
    return value
lab.step = cancel_after_first
try: run(engine, lab)
except InterruptedError: pass
else: raise AssertionError('Se esperaba cancelación entre pasos')
assert lab.state == 'cancelled' and len(lab.trace) == 1
lab = Lab(authorized=True)
with patch('experiments.agent_lab.lab.check_policy', side_effect=PermissionError('cuota')):
    try: run(engine, lab)
    except PermissionError: pass
    else: raise AssertionError('Se esperaba rechazo presupuestario')
assert not lab.trace
lab = Lab(authorized=True)
with patch.object(lab.provider, 'inspect', side_effect=RuntimeError('fallo')):
    try: run(engine, lab)
    except RuntimeError: pass
    else: raise AssertionError('Se esperaba error')
assert lab.state == 'failed'
print(engine, 'contrato aprobado')
