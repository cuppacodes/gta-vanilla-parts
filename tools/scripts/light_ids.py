import re, sys, glob, os
from collections import Counter
sizes = {"Position": 3, "BlendWeights": 4, "BlendIndices": 4, "Normal": 3, "Colour0": 4, "Colour1": 4, "TexCoord0": 2, "TexCoord1": 2, "TexCoord2": 2, "TexCoord3": 2, "Tangent": 4}
for fn in sorted(glob.glob(sys.argv[1] + "/*.yft.xml")):
    t = open(fn, encoding="utf8").read()
    shaders = re.findall(r"<Item>\s*<Name>([\w]+)</Name>\s*<FileName>", t)
    ids = Counter()
    for g in re.finditer(r"<ShaderIndex value=\"(\d+)\" />([\s\S]*?)</IndexBuffer>", t):
        si = int(g.group(1))
        if si >= len(shaders) or "lightsemissive" not in shaders[si]:
            continue
        body = g.group(2)
        fields = re.findall(r"<(\w+) />", re.search(r"<Layout type=\"\w+\">([\s\S]*?)</Layout>", body).group(1))
        if "Colour0" not in fields: continue
        off = sum(sizes[f] for f in fields[:fields.index("Colour0")])
        for line in re.search(r"<VertexBuffer>[\s\S]*?<Data>([\s\S]*?)</Data>", body).group(1).strip().split("\n"):
            ids[int(line.split()[off + 3])] += 1
    print(os.path.basename(fn), sorted(ids.items()))
