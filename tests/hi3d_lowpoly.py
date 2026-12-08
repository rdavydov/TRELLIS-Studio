import asyncio
import json
from threading import get_ident
from types import SimpleNamespace
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from hi3d_comfy import prepare_prompt, LOW_POLY, recipe_path, _sha
from hi3d_lowpoly import build_low_phase
from hi3d_workflow_options import settings, summary, schema

class LowPoly(unittest.TestCase):
    def test_graph_parity_and_budget(self):
        graph = prepare_prompt(LOW_POLY,'reference.png',{'335':{'target_tris':14000}})
        opts = summary(LOW_POLY, {'335':{'target_tris':14000}})
        self.assertEqual(opts['triangles'],14000)
        self.assertEqual(graph['335']['inputs']['target_tris'],14000)
        self.assertEqual(graph['337']['inputs']['mesh'],['335',0])
        self.assertEqual(graph['384']['inputs']['mesh'],['353',0])
        self.assertEqual(set(graph),{x['id'] for x in schema(LOW_POLY)['stages']})
        self.assertEqual(_sha(recipe_path(LOW_POLY)), (recipe_path(LOW_POLY).parents[1] / 'hi3d_lowpoly_recipe.sha256').read_text().strip())
        self.assertEqual(settings(LOW_POLY)['335']['target_tris'],12000)
        self.assertEqual(summary('hi3d_comfy_1024')['triangles'],0)
        self.assertEqual(summary('hi3d_comfy_1536')['triangles'],0)
        with self.assertRaises(ValueError): settings(LOW_POLY,{'335':{'target_tris':0}})
        with self.assertRaises(ValueError): settings(LOW_POLY,{'324':{'value':'not-an-executable'}})
        with self.assertRaises(ValueError): settings(LOW_POLY,{'374':{'atlas_size':4096},'377':{'texture_size':4096}})
        self.assertEqual(summary(LOW_POLY,{'374':{'atlas_size':4096},'377':{'texture_size':4096},'341':{'normal_map_resolution':4096}})['texture_size'],4096)

    def test_process_boundaries_and_routes(self):
        graph=prepare_prompt(LOW_POLY,'reference.png')
        g, b, p, m=(build_low_phase(graph,n,Path.cwd()/'job','blender') for n in ('geometry','uv','prompts','materials'))
        self.assertIn('47',g)
        self.assertIn('335',b); self.assertIn('341',b); self.assertNotIn('354',b)
        self.assertIn('356',p); self.assertNotIn('354',p); self.assertNotIn('341',p)
        self.assertIn('354',m); self.assertNotIn('356',m); self.assertNotIn('341',m)
        self.assertEqual(m['353']['inputs']['file'],['900',0])
        self.assertEqual(m['384']['inputs']['mesh'],['353',0])
        self.assertEqual(b['903']['inputs']['path'],m['900']['inputs']['path'])
        self.assertEqual(graph['383']['inputs']['input_1'],['342',0])

    def test_linux_inline_uv_finishes_on_the_owning_thread_and_preserves_history(self):
        from hi3d_comfy import _execution_failure, _run_inline_prompt

        expected_thread = get_ident()
        server = SimpleNamespace(asset_manager=object())
        cache_type = object()
        graph = {'5': {}, '12': {}}
        error = ('execution_error', dict(node_id='5', node_type='Bake', exception_type='ValueError',
                                           exception_message='Test failure; keep this diagnostic.'))
        for success in (True, False):
            with self.subTest(success=success):
                class Executor:
                    def __init__(inner, provided_server, **kwargs):
                        self.assertIs(provided_server, server)
                        self.assertEqual(kwargs, dict(cache_type=cache_type,
                            cache_args={'lru': 0, 'ram': 8, 'ram_inactive': 8},
                            asset_manager=server.asset_manager))
                    async def execute_async(inner, prompt, identifier, extra, outputs):
                        await asyncio.sleep(0)
                        self.assertEqual(get_ident(), expected_thread)
                        self.assertIs(prompt, graph)
                        self.assertEqual(identifier, 'uv-test')
                        self.assertEqual(extra, {'client_id': 'trellis-studio-hi3d'})
                        self.assertEqual(outputs, ['5', '12'])
                        inner.success = success
                        inner.status_messages = [] if success else [error]
                        inner.history_result = {'outputs': {'12': {}}, 'meta': {}}
                engine = SimpleNamespace(PromptExecutor=Executor, CacheType=SimpleNamespace(RAM_PRESSURE=cache_type))
                loop = asyncio.new_event_loop()
                try:
                    history = _run_inline_prompt(engine, loop, server, graph, 'uv-test', ['12', '5'])
                finally:
                    loop.close()
                self.assertEqual(history['outputs'], {'12': {}})
                self.assertIs(history['status']['completed'], success)
                self.assertEqual(history['status']['status_str'], 'success' if success else 'error')
                if not success:
                    self.assertIn('Bake', _execution_failure(history))


if __name__ == '__main__': unittest.main()
