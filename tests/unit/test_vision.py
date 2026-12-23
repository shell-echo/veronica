import base64
import hashlib
import unittest
from veronica.adapters.llm_provider_boundary import LlmMessage, ImageRef
from veronica.adapters.vision_boundary import image_scope, wire_message


class VisionTests(unittest.TestCase):
    def test_no_ambient_authority_and_wrong_bytes(self):
        ref = ImageRef('rev_' + '1'*32)
        msg = LlmMessage('user','check',image_refs=(ref,))
        self.assertEqual(msg.to_openai_dict(), dict(role='user',content='check'))
        with self.assertRaises(PermissionError):
            wire_message(msg,'m','p')
        with self.assertRaises(ValueError):
            LlmMessage('system','test',image_refs=(ref,))
        png = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        for raw, revision in [(png,'rev_'+'2'*32), (b'x'*4194305, ref.revision_id), (b'fake',ref.revision_id)]:
            row = dict(revision_id=revision,status='available',representation='png',media_type='image/png',
                       byte_length=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            with image_scope(lambda *_:(row,raw)), self.assertRaises(PermissionError):
                wire_message(msg,'m','p')

    def test_nested_route_preserves_parent_receipt_on_failure(self):
        from veronica.adapters.llm_provider_boundary import RoutingLlmProviderAdapter
        router = RoutingLlmProviderAdapter(tenant_id='t', resolve_provider_fn=lambda *_: None, fallback_provider=None)
        with router.pin_route(None):
            router._local.last_receipt = {'executed_provider_id':'parent'}
            with self.assertRaises(RuntimeError), router.pin_route(None):
                router._local.last_receipt = {'executed_provider_id':'vision'}
                raise RuntimeError
            self.assertEqual(router.last_execution_receipt(), {'executed_provider_id':'parent'})
