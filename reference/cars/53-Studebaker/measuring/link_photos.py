"""Puts the photos under the numbers the other scripts here use, as user2/N.png."""
import os

NAMES = {1: 'green-rear-quarter', 2: 'red-side', 3: 'red-rear-quarter', 4: 'aqua-rear', 5: 'green-rear', 6: 'hyman-front-left', 7: 'hyman-front-right', 8: 'hyman-rear-right',
         9: 'hyman-rear-left', 21: 'hyman-grille-right', 22: 'hyman-grilles-front', 23: 'hyman-grille-left', 24: 'hyman-hood-emblem-2', 27: 'hyman-pillar-script',
         28: 'hyman-rear-close', 29: 'hyman-rear-corner', 34: 'hyman-front', 35: 'hyman-rear', 36: 'hood-emblem-hyman'}
os.makedirs('user2', exist_ok=True)
os.makedirs('out', exist_ok=True)
for n, name in NAMES.items():
    if not os.path.exists(f'user2/{n}.png'):
        os.symlink(f'../../photos/{name}.png', f'user2/{n}.png')
