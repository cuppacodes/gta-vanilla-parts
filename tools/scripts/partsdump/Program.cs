// usage: partsdump <outdir> list                      -> print every vehicle-ish yft/ytd with its rpf path (no export)
//        partsdump <outdir> export [name ...]         -> per model: <outdir>/<name>/<name>.yft.xml + textures (.dds); no names = all
// GTA path from env GTA5_DIR (legacy gen8 install). Later archives (dlc, update) override earlier ones for the same name.
using CodeWalker.GameFiles;
using CodeWalker.Utils;
var gta = Environment.GetEnvironmentVariable("GTA5_DIR") ?? throw new Exception("set GTA5_DIR to the GTA V install folder");
var outd = args[0]; Directory.CreateDirectory(outd);
var mode = args[1];
var want = args.Skip(2).Select(a => a.ToLower()).ToHashSet();
GTA5Keys.LoadFromPath(gta, false, null);
var m = new RpfManager();
m.Init(gta, false, s => { }, s => Console.Error.WriteLine(s), false, true);
foreach (var s in new[] { "vehicle_paint1","vehicle_paint2","vehicle_paint3","vehicle_paint4","vehicle_paint5","vehicle_paint6","vehicle_paint7","vehicle_paint8","vehicle_paint9","vehicle_vehglass","vehicle_vehglass_inner","vehicle_interior","vehicle_interior2","vehicle_mesh","vehicle_shuts","vehicle_lightsemissive","vehicle_lights","vehicle_emissive_opaque","vehicle_emissive_alpha","vehicle_generic","vehicle_decal","vehicle_decal2","vehicle_badges","vehicle_tire","vehicle_licenseplate","vehicle_detail","vehicle_detail2","vehicle_cutout","vehicle_basic","vehicle_blurredrotor","vehicle_blurredrotor_emissive","vehicle_mesh2_enveff","vehicle_mesh_enveff","vehicle_dash_emissive","vehicle_dash_emissive_opaque","vehicle_nosplash","vehicle_tire_emissive","vehicle_cloth","vehicle_cloth2","vehicle_track","vehicle_track2","vehicle_track_emissive","vehicle_track_ammo" }) JenkIndex.Ensure(s);

// collect: name -> last entry (archives enumerate base game first, then update / dlc, so the last one wins)
bool Vehicly(string p) { p = p.ToLower().Replace('\\', '/'); return p.Contains("/vehicles.rpf/") || p.Contains("/vehicles_") && p.Contains(".rpf/") || p.Contains("/vehshare") || p.Contains("/cars.rpf/") || p.Contains("/vehicles/"); }
var yfts = new Dictionary<string, RpfFileEntry>(); var ytds = new Dictionary<string, List<RpfFileEntry>>();
foreach (var rpf in m.AllRpfs) {
    if (rpf.AllEntries == null) continue;
    foreach (var e in rpf.AllEntries) {
        if (e is not RpfFileEntry fe) continue;
        var n = e.Name.ToLower();
        if (!(n.EndsWith(".yft") || n.EndsWith(".ytd")) || !Vehicly(e.Path)) continue;
        if (mode == "list") { Console.WriteLine(e.Path); continue; }
        if (n.EndsWith(".yft")) yfts[n[..^4]] = fe; else { if (!ytds.TryGetValue(n[..^4], out var l)) ytds[n[..^4]] = l = new(); l.Add(fe); }
    }
}
if (mode == "list") return;
if (mode == "meta") {   // vehicles.meta facts per model -> <out>/vehicles_meta.json (latest archive wins)
    var res = new SortedDictionary<string, Dictionary<string, string>>();
    foreach (var rpf in m.AllRpfs) {
        if (rpf.AllEntries == null) continue;
        foreach (var e in rpf.AllEntries) {
            if (e.Name.ToLower() != "vehicles.meta") continue;
            try {
                var xd = System.Xml.Linq.XDocument.Parse(System.Text.Encoding.UTF8.GetString(m.GetFileData(e.Path)).TrimStart('\uFEFF'));
                foreach (var it in xd.Descendants("modelName").Select(x => x.Parent)) {
                    string G(string n) => it.Element(n)?.Value?.Trim();
                    var d = new Dictionary<string, string>();
                    foreach (var n in new[] { "gameName", "vehicleMakeName", "txdName", "handlingId", "type", "vehicleClass", "dashboardType", "wheelScale", "wheelScaleRear", "plateType", "layout", "audioNameHash" })
                        if (G(n) != null) d[n] = G(n);
                    d["pack"] = e.Path;
                    res[G("modelName").ToLower()] = d;
                }
            } catch (Exception ex) { Console.WriteLine(e.Path + " meta ERROR " + ex.Message); }
        }
    }
    File.WriteAllText(Path.Combine(outd, "vehicles_meta.json"), System.Text.Json.JsonSerializer.Serialize(res, new System.Text.Json.JsonSerializerOptions { WriteIndented = true }));
    Console.WriteLine("meta: " + res.Count + " models");
    return;
}
if (mode == "find") {   // partsdump <out> find <texture>... : which vehicle ytd / yft holds it
    foreach (var kv in ytds) foreach (var fe in kv.Value) {
        try { var ytd = m.GetFile<YtdFile>(fe); var names = ytd?.TextureDict?.Textures?.data_items?.Select(t => t.Name.ToLower()) ?? new string[0];
            foreach (var w in want) if (names.Contains(w)) Console.WriteLine(w + " : " + fe.Path); } catch { }
    }
    return;
}
if (mode == "tex") {   // partsdump <out> tex <name>... : list the textures inside every ytd copy with that name (also name+hi)
    foreach (var w in want) foreach (var k in new[] { w, w + "+hi" }) if (ytds.TryGetValue(k, out var l)) foreach (var fe in l) {
        var ytd = m.GetFile<YtdFile>(fe);
        Console.WriteLine(fe.Path + ": " + string.Join(", ", ytd?.TextureDict?.Textures?.data_items?.Select(t => t.Name) ?? new string[0]));
    }
    return;
}

// shared textures every vehicle falls back on
var sharedDone = new HashSet<string>();
void SaveTextures(RpfFileEntry fe, string dir) {
    try {
        var ytd = m.GetFile<YtdFile>(fe);
        if (ytd?.TextureDict?.Textures?.data_items == null) return;
        Directory.CreateDirectory(dir);
        foreach (var t in ytd.TextureDict.Textures.data_items) {
            var f = Path.Combine(dir, t.Name + ".dds");
            if (File.Exists(f)) continue;
            File.WriteAllBytes(f, DDSIO.GetDDSFile(t));
        }
    } catch (Exception ex) { Console.WriteLine(fe.Path + " ytd ERROR " + ex.Message); }
}
void SaveAll(string key, string dir) { if (ytds.TryGetValue(key, out var l)) for (int k = l.Count - 1; k >= 0; k--) SaveTextures(l[k], dir); }   // newest first, existing files win
foreach (var sh in ytds.Keys.Where(k => (k.StartsWith("vehshare") || k.StartsWith("vehicles_")) && !k.Contains('+')).ToList()) SaveAll(sh, Path.Combine(outd, "_shared"));

int ok = 0, bad = 0;
foreach (var kv in yfts) {
    var name = kv.Key;
    if (want.Count > 0 && !want.Contains(name)) continue;
    var car = name.EndsWith("_hi") ? name[..^3] : name;           // _hi lives beside its base file
    var dir = Path.Combine(outd, car);
    if (File.Exists(Path.Combine(dir, name + ".yft.xml"))) { ok++; continue; }   // resume
    try {
        Directory.CreateDirectory(dir);
        var yft = m.GetFile<YftFile>(kv.Value);
        File.WriteAllText(Path.Combine(dir, name + ".yft.xml"), YftXml.GetXml(yft, dir));
        SaveAll(car, dir); SaveAll(car + "+hi", dir); SaveAll("vehicles_" + car + "_interior", dir);   // +hi only fills textures the base dictionary lacks
        if (name != car) SaveAll(name, dir);
        var srcFile = Path.Combine(dir, "_source.txt");   // which archive each file came from (latest override wins)
        File.AppendAllText(srcFile, name + ".yft <- " + kv.Value.Path + "\n");
        if (ytds.TryGetValue(car, out var te3)) File.AppendAllText(srcFile, car + ".ytd <- " + string.Join(" | ", te3.Select(x => x.Path)) + "\n");
        Console.WriteLine("ok " + name + "  <- " + kv.Value.Path); ok++;
    } catch (Exception ex) { Console.WriteLine("FAIL " + name + " " + ex.Message); bad++; }
}
Console.WriteLine($"done: {ok} ok, {bad} failed");
