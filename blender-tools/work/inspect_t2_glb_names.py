import json
import pathlib
import struct
import sys

path = pathlib.Path(sys.argv[-1])
data = path.read_bytes()
if data[:4] != b'glTF':
    raise RuntimeError(f'Not a GLB file: {path}')
json_length = struct.unpack_from('<I', data, 12)[0]
document = json.loads(data[20:20 + json_length])
names = [node.get('name', '') for node in document.get('nodes', [])]
block_125 = [name for name in names if name.startswith('125-')]
block_131 = [name for name in names if name.startswith('131-')]
print('GLB:', path, 'bytes:', len(data), 'nodes:', len(names))
print('125 named seat objects:', len(block_125), 'first:', block_125[:5], 'last:', block_125[-5:])
print('has 125-24-48:', '125-24-48' in block_125, '131 named objects:', len(block_131))
