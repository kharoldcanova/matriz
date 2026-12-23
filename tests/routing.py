"""Decisiones reproducibles, sin consultar hardware ni modelos."""
from pathlib import Path
import runpy
import unittest

runtime=runpy.run_path(str(Path('.matriz/matriz')))
choose=runtime['route_for']
small,medium,large=(f'ollama/matriz-qwen35-{n}b:64k' for n in (2,4,9))
paid='example/planner'
assigned=dict(plan=paid,obrero=medium,rapido=small,test=medium,revisar=large,explore=large)

class Routes(unittest.TestCase):
    def route(self,task,policy='auto',memory=(8,5)):
        return choose('flujo',task,assigned,policy,memory,True)[0]

    def test_project_choices(self):
        options=runtime['policies_for']
        self.assertIn('externo',options('hibrido',paid))
        for mode in ['eco','balanced','hibrido']:
            self.assertNotIn('externo',options(mode,medium))

    def test_fast(self):
        r=self.route('Corrige una errata del README')
        self.assertEqual(list(r.values()),[small,medium,medium,medium])
        self.assertEqual(assigned['plan'],paid)

    def test_common(self):
        r=self.route('Agrega un botón al formulario')
        self.assertEqual(list(r.values()),[medium,medium,medium,large])

    def test_protected_roles(self):
        for policy in ['auto','fijo','local','externo']:
            r=self.route('Diseña la arquitectura para los pagos',policy)
            self.assertEqual(r['plan'],large if policy=='local' else paid)
            self.assertTrue(all(m.startswith('ollama/') for k,m in r.items() if k!='plan'))
        with self.assertRaises(ValueError):
            choose('obrero','tarea',dict(assigned,obrero=paid),'fijo',(10,6),True)

    def test_fixed_and_resource_limits(self):
        self.assertEqual(self.route('Una tarea','fijo',(2,0))['revisar'],large)
        self.assertEqual(self.route('Una tarea','auto',(8,0))['revisar'],medium)
        for memory in [(2,0),(None,None)]:
            self.assertEqual(set(self.route('Una tarea','auto',memory).values()),{small})
            self.assertEqual(set(self.route('Arquitectura','local',memory).values()),{small})

    def test_local_profiles_never_promote(self):
        for policy in ['auto','fijo','local']:
            r,_=choose('flujo','Diseña la arquitectura',dict(assigned,plan=medium),policy,(12,4),False)
            self.assertNotIn(paid,r.values())
        with self.assertRaises(ValueError):
            choose('flujo','Diseña la arquitectura',dict(assigned,plan=medium),'externo',(12,4),False)

    def test_direct(self):
        self.assertEqual(choose('plan','Hola',assigned,'auto',(10,3),True)[0],{'plan':paid})
        self.assertNotEqual(choose('plan','Hola',assigned,'local',(10,3),True)[0]['plan'],paid)
        self.assertEqual(choose('explore','requiere pagos',assigned,'auto',(10,3),True)[0],{'explore':large})

unittest.main()
