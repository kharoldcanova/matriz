"""Pruebas focalizadas de controles primarios, grupos y compatibilidad (sin modelos)."""
import unittest
from pathlib import Path

source=(Path(__file__).resolve().parents[1]/'setup-matriz.sh').read_text()
code=source.split('\nSETUP\n',1)[1].rsplit('\nMATRIZ\n',1)[0]
app={'__name__':'matriz_test'}
exec(compile(code,'matriz','exec'),app)


class Controls(unittest.TestCase):
    def test_every_command_and_alias_is_classified(self):
        all_names=set(app['COMMANDS'])|set(app['SDD_COMMANDS'])|set(app['FLOW_SHORTCUTS'])
        self.assertEqual(set(app['COMMAND_CLASSIFICATION']),all_names)
        categories={'accion','configuracion','diagnostico','ayuda','compatibilidad'}
        for name in (*all_names,*app['ALIASES']):
            self.assertIn(app['command_category'](name),categories)
        for alias,target in app['ALIASES'].items():
            self.assertEqual(app['command_category'](alias),app['command_category'](target))
        self.assertEqual(app['command_category']('/simular'),'compatibilidad')
        self.assertEqual(app['command_category']('/context'),'diagnostico')

    def test_exactly_five_primary_controls(self):
        keys=[row[0] for row in app['PRIMARY_ACTIONS']]
        labels=[row[1] for row in app['PRIMARY_ACTIONS']]
        shortcuts=[row[3] for row in app['PRIMARY_ACTIONS']]
        self.assertEqual(keys,['crear','aprobar','ejecutar','revisar','detener'])
        self.assertEqual(labels,['Crear plan','Aprobar/Rechazar','Revisar tarea','Revisar','Detener'])
        self.assertEqual(shortcuts,['Enter','s/Enter','Enter','F3','Ctrl+C'])
        for _,_,description,_ in app['PRIMARY_ACTIONS']:
            self.assertTrue(description.strip())

    def test_exactly_three_secondary_groups(self):
        self.assertEqual(list(app['SECONDARY_GROUPS']),['configuracion','diagnostico','ayuda'])
        self.assertEqual(app['GROUP_TITLES'],{'configuracion':'Configuración',
                                              'diagnostico':'Diagnóstico','ayuda':'Ayuda'})
        self.assertEqual([app['entry_label'](row[0]) for row in app['group_options']('ayuda')],
                         ['Guía rápida','Lista completa'])
        config=[row[0] for row in app['group_options']('configuracion')]
        self.assertIn('@config:ajustes',config)
        self.assertIn('@config:models',config)
        self.assertIn('@config:provider',config)
        self.assertIn('@config:auto',config)
        diag=[row[0] for row in app['group_options']('diagnostico')]
        self.assertIn('@diag:usage',diag)
        self.assertIn('@diag:resources',diag)
        self.assertIn('@diag:agents',diag)
        # Un grupo solo contiene opciones propias, con etiqueta y destino conocido.
        for group,options in app['SECONDARY_GROUPS'].items():
            for cmd,arg,desc in options:
                self.assertTrue(cmd.startswith('@') and desc.strip())
                self.assertIn(cmd,app['ENTRY_LABELS'])
                self.assertEqual(arg,'')
                if cmd not in ('@config:auto','@ayuda:rapida','@ayuda:comandos'):
                    self.assertIn(app['GROUP_COMMANDS'][cmd],app['COMMANDS'])

    def test_availability_by_context(self):
        self.assertEqual(app['action_availability'](),
                         {'crear':True,'aprobar':False,'ejecutar':False,'revisar':False,'detener':False})
        self.assertEqual(app['action_availability']({'confirming':True}),
                         {'crear':False,'aprobar':True,'ejecutar':False,'revisar':False,'detener':True})
        self.assertEqual(app['action_availability']({'running':True}),
                         {'crear':False,'aprobar':False,'ejecutar':False,'revisar':False,'detener':True})
        self.assertEqual(app['action_availability']({'answering':True}),
                         {'crear':False,'aprobar':False,'ejecutar':False,'revisar':False,'detener':True})
        tasks=app['action_availability']({'tasks':True,'review':True})
        self.assertTrue(tasks['crear'] and tasks['ejecutar'] and tasks['revisar'] and tasks['detener'] is False)
        self.assertFalse(app['action_availability']({'tasks':True,'running':True})['ejecutar'])

    def test_root_menu_is_contextual_not_command_catalog(self):
        labels=lambda ctx: [app['entry_label'](row[0]) for row in app['suggestions']('/',False,ctx)]
        self.assertEqual(labels(None),['Crear plan','Configuración','Diagnóstico','Ayuda'])
        self.assertEqual(labels({'tasks':True}),
                         ['Crear plan','Revisar tarea','Configuración','Diagnóstico','Ayuda'])
        self.assertEqual(labels({'tasks':True,'review':True}),
                         ['Crear plan','Revisar tarea','Revisar','Configuración','Diagnóstico','Ayuda'])
        self.assertEqual(labels({'tasks':True,'copy':True}),labels({'tasks':True}))
        self.assertEqual(labels({'confirming':True}),
                         ['Aprobar/Rechazar','Detener','Configuración','Diagnóstico','Ayuda'])
        self.assertEqual(labels({'running':True}),
                         ['Detener','Configuración','Diagnóstico','Ayuda'])
        for context in (None,{'tasks':True,'review':True},{'tasks':True,'copy':True},
                        {'confirming':True},{'running':True}):
            entries=app['suggestions']('/',True,context)
            self.assertTrue(all(cmd.startswith('@') for cmd,_,_ in entries))
            self.assertEqual(len({cmd for cmd,_,_ in entries}),len(entries))
            # Ningún comando o alias heredado se duplica en el menú inicial.
            self.assertFalse((set(app['COMMANDS'])|set(app['ALIASES']))
                             & {cmd for cmd,_,_ in entries})

    def test_prefix_aliases_and_auto_options_stay_compatible(self):
        for name in (*app['COMMANDS'],*app['ALIASES'],*app['SDD_COMMANDS']):
            if name in app['SDD_COMMANDS']:
                self.assertEqual(app['suggestions'](name,True)[0][0],name)
            else:
                self.assertEqual(app['suggestions'](name)[0][0],name)
        self.assertEqual([row[0] for row in app['suggestions']('/mo')],['/models'])
        self.assertEqual([row[0] for row in app['suggestions']('/auto ')],
                         ['/auto off','/auto on'])
        self.assertEqual(app['suggestions']('/ru')[0][0],'/ruta')
        self.assertEqual(app['suggestions']('/simular')[0][0],'/simular')
        self.assertEqual(app['suggestions']('/inexistente'),[])
        self.assertIsNone(app['suggestions']('texto /'))
        self.assertIsNone(app['suggestions']('/plan tarea'))
        self.assertEqual(app['command_help']('/ruta'),app['command_help']('ruta'))
        self.assertIn('/simular corrige el README',app['command_help']('simular'))
        self.assertIn('desactivado',app['command_help']('explore',False))

    def test_full_catalog_available_from_help(self):
        quick=app['quick_help'](True)
        for text in ('Crear plan','Aprobar/Rechazar','Revisar tarea','Revisar','Detener',
                     'Configuración','Diagnóstico','Ayuda','Ctrl+C','/explore',
                     'F6','F5'):
            self.assertIn(text,quick)
        full=app['help_text'](True)
        for heading in ('ACCIONES PRINCIPALES','CONFIGURACIÓN Y AJUSTES','DIAGNÓSTICO',
                        'AYUDA','COMPATIBILIDAD Y COMANDOS AVANZADOS'):
            self.assertIn(heading,full)
        for name in (*app['COMMANDS'],*app['SDD_COMMANDS'],*app['ALIASES'],*app['FLOW_SHORTCUTS']):
            self.assertIn(name,full)
        self.assertIn('/usage y /context comparten función',full)
        self.assertIn('/simular→/ruta',full)
        self.assertIn('SDD desactivado',app['help_text'](False))
        self.assertNotIn('SDD desactivado',app['help_text'](True))
        self.assertNotIn('Copiar plan / resultado',app['help_text'](True))
        self.assertIn('Ctrl+C Detener',app['help_text'](True))
        self.assertIn('/detalle',full)
        self.assertIn('selección',quick)
        self.assertIn('copia con su atajo',quick)

    def test_mouse_selection_and_optional_copy_on_select_are_documented(self):
        self.assertIn('c.mousemask(0)',source)
        self.assertNotIn('c.mousemask(self.mouse)',source)
        readme=(Path(__file__).resolve().parents[1]/'README.md').read_text()
        for text in ('no captura el ratón','copiar al seleccionar','Ctrl+Shift+C'):
            self.assertIn(text,readme)


if __name__=='__main__':
    unittest.main()
