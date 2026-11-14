import copy
import json
import unittest

from backend.core.artifact_models import ArtifactCreateInput


CHART = {'kind': 'bar', 'labels': ['Q1', 'Q2'],
         'series': [{'label': 'Revenue', 'values': [3, 7]}]}
GRAPH = {'nodes': [{'id': 'start', 'label': 'Start'}, {'id': 'end', 'label': 'Finish'}],
         'edges': [{'source': 'start', 'target': 'end', 'label': 'Next'}]}


def visual(kind, data):
    return {'type': kind, 'title': 'Synthetic visual', 'entrypoint': 'data.json',
            'files': [{'path': 'data.json', 'media_type': 'application/json', 'content': json.dumps(data)}]}


class VisualSchemaTests(unittest.TestCase):
    def test_chart_and_graph_are_validated_in_the_saved_manifest(self):
        for kind, data in [('chart', CHART), ('diagram', GRAPH)]:
            self.assertEqual(ArtifactCreateInput.model_validate(visual(kind, data)).type, kind)

    def test_chart_limits_and_executable_options_are_rejected(self):
        for edit in [lambda c: c.update(options={'onClick': 'evil()'}),
                     lambda c: c.update(series=c['series'] * 9),
                     lambda c: c['series'][0].update(values=[float('nan'), 7]),
                     lambda c: c['series'][0].update(values=[True, 7]),
                     lambda c: c['series'][0].update(values=[3]),
                     lambda c: c.update(labels=['<img src=x>', 'Q2']),
                     lambda c: c.update(labels=['X'] * 1001, series=[{'label': 'A', 'values': [1] * 1001}])]:
            c = copy.deepcopy(CHART); edit(c)
            with self.subTest(data=str(c)[:80]), self.assertRaises(ValueError):
                ArtifactCreateInput.model_validate(visual('chart', c))

    def test_graph_references_limits_and_directives_are_rejected(self):
        for edit in [lambda g: g.update(nodes=g['nodes'] * 51),
                     lambda g: g.update(edges=g['edges'] * 201),
                     lambda g: g['edges'][0].update(target='missing'),
                     lambda g: g['nodes'][1].update(id='start'),
                     lambda g: g['nodes'][0].update(label='%%{init: evil}%%'),
                     lambda g: g['nodes'][0].update(href='https://example.com')]:
            g = copy.deepcopy(GRAPH); edit(g)
            with self.subTest(data=str(g)[:80]), self.assertRaises(ValueError):
                ArtifactCreateInput.model_validate(visual('diagram', g))

    def test_visuals_require_one_json_file_without_duplicate_keys(self):
        for kind, data in [('chart', CHART), ('diagram', GRAPH)]:
            v = visual(kind, data); v['files'].append({'path': 'evil.js', 'media_type': 'text/javascript', 'content': 'evil()'})
            with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)
        v = visual('chart', CHART); v['files'][0]['content'] = '{"kind":"bar","kind":"line"}'
        with self.assertRaises(ValueError): ArtifactCreateInput.model_validate(v)
