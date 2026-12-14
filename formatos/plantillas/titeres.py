"""Personajes animados por código (formatos/titeres): cubo, bola, pixel, animal, bebé, sobre tomas reales."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'titeres'))
import motor


def render(spec_dir, ficha, out, seed=1, red='ig'):
    return motor.render(spec_dir, ficha, out, seed=seed, red=red)
