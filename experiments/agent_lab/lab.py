"""Experimento aislado: roles deterministas, sin credenciales ni red."""
import argparse
import json
import os
import time
from threading import Event
from core.orchestrator import DirectRequest, check_policy
from providers.synthetic import SyntheticProvider

ROLES = ('proposal', 'critic', 'synthesis')

class Lab:
    def __init__(self, cancel=None, max_steps=3, authorized=False, provider=None):
        self.cancel = cancel or Event()
        self.max_steps = max_steps
        self.authorized = authorized
        self.provider = provider or SyntheticProvider()
        self.trace = []
        self.state = 'ready'

    def step(self, role, previous):
        if self.cancel.is_set():
            self.state = 'cancelled'
            raise InterruptedError('Cancelación local')
        if not self.authorized or len(self.trace) >= self.max_steps or role != ROLES[len(self.trace)]:
            self.state = 'denied'
            raise PermissionError('Autorización o límite de pasos insuficiente')
        # El proveedor es estrictamente sintético: no se admite ningún adaptador externo.
        if type(self.provider) is not SyntheticProvider:
            self.state = 'denied'
            raise PermissionError('Solo se permite el proveedor sintético')
        request = DirectRequest('synthetic', 'echo', 'fixture')
        active = {'public_id': 'demo', 'provider': 'synthetic', 'external_id': 'nexus-demo', 'auth_state': 'verified', 'active': True}
        try:
            check_policy(active, self.provider.inspect(), request)
        except PermissionError:
            self.state = 'denied'
            raise
        self.state = 'running'
        if role == 'proposal':
            result = 'Propuesta: estudiar con sesiones semanales. Incertidumbre: tiempo disponible.'
        elif role == 'critic':
            result = f'Revisión de [{previous}]: falta validar horarios y carga real; desacuerdo: frecuencia no demostrada.'
        else:
            result = f'Síntesis de [{previous}]: probar sesiones y medir carga; incertidumbre y desacuerdo permanecen abiertos.'
        self.trace.append({'role': role, 'provider_label': {'proposal':'fixture-A', 'critic':'fixture-B', 'synthesis':'fixture-A'}[role], 'output': result})
        if len(self.trace) == 3:
            self.state = 'completed'
        return result


def run(engine, lab):
    try:
        if engine == 'native':
            output = ''
            for role in ROLES:
                output = lab.step(role, output)
        elif engine == 'langgraph':
            from typing import TypedDict
            from langgraph.graph import StateGraph, START, END
            class State(TypedDict):
                output: str
            graph = StateGraph(State)
            for role in ROLES:
                graph.add_node(role, lambda state, role=role: {'output': lab.step(role, state['output'])})
            graph.add_edge(START, ROLES[0])
            graph.add_edge(ROLES[0], ROLES[1])
            graph.add_edge(ROLES[1], ROLES[2])
            graph.add_edge(ROLES[2], END)
            output = graph.compile().invoke({'output': ''}, config={'recursion_limit': 5})['output']
        elif engine == 'pydantic':
            os.environ['PYDANTIC_AI_NO_BANNER'] = '1'
            os.environ['PYDANTIC_AI_NO_VERSION_CHECK'] = '1'
            from pydantic_ai import Agent
            from pydantic_ai.models.function import FunctionModel
            from pydantic_ai.messages import ModelResponse, TextPart
            output = ''
            for role in ROLES:
                def fixture(messages, info, role=role, previous=output):
                    return ModelResponse(parts=[TextPart(lab.step(role, previous))])
                agent = Agent(FunctionModel(fixture), name=role, retries=0)
                output = agent.run_sync('Ejecutar fixture sintético').output
        else:
            raise ValueError('Motor desconocido')
        return output
    except (PermissionError, InterruptedError):
        raise
    except Exception:
        lab.state = 'failed'
        raise

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('engine', choices=['native', 'langgraph', 'pydantic'])
    args = parser.parse_args()
    lab = Lab(authorized=True)
    start = time.perf_counter()
    result = run(args.engine, lab)
    print(json.dumps({'engine': args.engine, 'state': lab.state, 'trace': lab.trace, 'result': result, 'seconds': time.perf_counter()-start}, ensure_ascii=False, indent=2))
