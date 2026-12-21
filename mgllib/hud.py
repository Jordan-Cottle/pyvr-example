from array import array

import moderngl
import pygame

from . import windowing
from .elements import ElementSingleton


class HUD(ElementSingleton):
    def __init__(self):
        super().__init__()

        self.ctx = self.e['MGL'].ctx

        self.program = self.e['MGL'].program('data/shaders/quad.vert', 'data/shaders/hud.frag')

        self.quad_buffer = self.ctx.buffer(data=array('f', [
            # position (x, y) , texture coordinates (x, y)
            -1.0, 1.0, 0.0, 0.0,
            -1.0, -1.0, 0.0, 1.0,
            1.0, 1.0, 1.0, 0.0,
            1.0, -1.0, 1.0, 1.0,
        ]))

        self.quad_vao = self.ctx.vertex_array(self.program, [(self.quad_buffer, '2f 2f', 'vert', 'texcoord')])

        self.blood_flash = 0

        # Windowing backend overlay, top-centre.
        self.text_program = self.e['MGL'].program('data/shaders/quad.vert', 'data/shaders/hud_text.frag')
        font = pygame.font.Font('data/rubik_medium.ttf', size=36)
        text = font.render(windowing.info_string(), True, (255, 255, 255))
        pad = 10
        surf = pygame.Surface((text.get_width() + 2 * pad, text.get_height() + 2 * pad), pygame.SRCALPHA)
        surf.fill((0, 0, 0, 160))
        surf.blit(text, (pad, pad))
        self.text_texture = self.e['MGL'].pg2tx(surf)
        self.text_texture.filter = (moderngl.LINEAR, moderngl.LINEAR)

        # NDC quad, top-centre; v=0 at the top edge, aspect ~ text on Quest eyes.
        x0, x1 = -0.28, 0.28
        y_top, y_bottom = 0.55, 0.48
        self.text_buffer = self.ctx.buffer(data=array('f', [
            # position (x, y) , texture coordinates (x, y)
            x0, y_top, 0.0, 0.0,
            x0, y_bottom, 0.0, 1.0,
            x1, y_top, 1.0, 0.0,
            x1, y_bottom, 1.0, 1.0,
        ]))
        self.text_vao = self.ctx.vertex_array(self.text_program, [(self.text_buffer, '2f 2f', 'vert', 'texcoord')])

    def flash(self):
        self.blood_flash = 0.5

    def update(self):
        self.blood_flash = max(0, self.blood_flash - self.e['XRWindow'].dt)

    def render(self):
        self.program['blood_flash'].value = self.blood_flash

        self.e['MGL'].ctx.screen.depth_mask = False
        self.quad_vao.render(mode=moderngl.TRIANGLE_STRIP)

        # No depth test: hands/gun shouldn't clip the overlay.
        self.ctx.disable(moderngl.DEPTH_TEST)
        self.text_texture.use(0)
        self.text_program['tex'].value = 0
        self.text_vao.render(mode=moderngl.TRIANGLE_STRIP)
        self.ctx.enable(moderngl.DEPTH_TEST)

        self.e['MGL'].ctx.screen.depth_mask = True