// usage: kitdump <outdir> meta <model>...      -> carcols/vehicles/carvariations (ymt/meta) files mentioning any model
//        kitdump <outdir> yft <name>...        -> vanilla yft XML (all matching, path-suffixed)
//        kitdump <outdir> file <path.yft>...   -> XML of local yfts (gen8 loads; gen9 / Enhanced yfts do not)
//        kitdump <outdir> rel|awc <path>...    -> XML of local audio files (.dat54.rel / .dat151.rel / .awc)
// GTA path from env GTA5_DIR (only meta/yft read the game).
using CodeWalker.GameFiles;
using System.Text;
var gta = Environment.GetEnvironmentVariable("GTA5_DIR") ?? throw new Exception("set GTA5_DIR to the GTA V install folder");
var outd = args[0]; Directory.CreateDirectory(outd);
var mode = args[1]; var names = args.Skip(2).Select(a => a.ToLower()).ToList();
if (mode == "rel" || mode == "awc") {  // kitdump <outdir> rel|awc <path>... -> XML of local audio files
    foreach (var path in args.Skip(2)) {
        var data = File.ReadAllBytes(path);
        var entry = new RpfBinaryFileEntry { Name = Path.GetFileName(path), FileSize = (uint)data.Length };
        string xml;
        if (mode == "rel") { var rel = new RelFile(); rel.Load(data, entry); xml = RelXml.GetXml(rel); }
        else { var awc = new AwcFile(); awc.Load(data, entry); xml = AwcXml.GetXml(awc, Path.Combine(outd, Path.GetFileName(path) + "_streams")); }
        var f = Path.Combine(outd, Path.GetFileName(path) + ".xml");
        File.WriteAllText(f, xml); Console.WriteLine(path + " -> " + f);
    }
    return;
}
if (mode == "file") {  // kitdump <outdir> file <path.yft>... -> XML of local yfts
    foreach (var path in args.Skip(2)) {
        var y = new YftFile(); y.Load(File.ReadAllBytes(path));
        var f = Path.Combine(outd, Path.GetFileName(path) + ".xml");
        File.WriteAllText(f, YftXml.GetXml(y, "")); Console.WriteLine(path + " -> " + f);
    }
    return;
}
GTA5Keys.LoadFromPath(gta, false, null);
var m = new RpfManager();
m.Init(gta, false, s => { }, s => Console.Error.WriteLine(s), false, true);
foreach (var n in names) { JenkIndex.Ensure(n); }
foreach (var s in new[] { "vehicle_paint1","vehicle_paint2","vehicle_paint3","vehicle_paint4","vehicle_paint5","vehicle_paint6","vehicle_paint7","vehicle_paint8","vehicle_paint9","vehicle_vehglass","vehicle_vehglass_inner","vehicle_interior","vehicle_interior2","vehicle_mesh","vehicle_shuts","vehicle_lightsemissive","vehicle_lights","vehicle_emissive_opaque","vehicle_emissive_alpha","vehicle_generic","vehicle_decal","vehicle_decal2","vehicle_badges","vehicle_tire","vehicle_licenseplate","vehicle_detail","vehicle_detail2","vehicle_cutout","vehicle_basic","vehicle_blurredrotor","vehicle_blurredrotor_emissive","vehicle_mesh2_enveff","vehicle_mesh_enveff","vehicle_dash_emissive","vehicle_dash_emissive_opaque","vehicle_nosplash","vehicle_tire_emissive","vehicle_cloth","vehicle_cloth2","vehicle_track","vehicle_track2","vehicle_track_emissive","vehicle_track_ammo","vehicle_shuts" }) JenkIndex.Ensure(s);
int i = 0;
foreach (var rpf in m.AllRpfs) {
    if (rpf.AllEntries == null) continue;
    foreach (var e in rpf.AllEntries) {
        var n = e.Name.ToLower();
        try {
        if (mode == "meta") {
            if (!(n.StartsWith("carcols") || n.StartsWith("vehicles") || n.StartsWith("carvariations")) || !(n.EndsWith(".ymt") || n.EndsWith(".meta"))) continue;
            var data = m.GetFileData(e.Path);
            string xml = n.EndsWith(".meta") && data.Length > 4 && data[0] == '<' ? Encoding.UTF8.GetString(data) : MetaXml.GetXml((RpfFileEntry)e, data, out var fn);
            if (xml == null) continue;
            var lx = xml.ToLower();
            if (!names.Any(x => lx.Contains(x))) continue;
            var f = Path.Combine(outd, (++i) + "__" + e.Path.Replace('\\', '/').Replace("/", "~").Replace(":", "") + ".xml");
            File.WriteAllText(f, xml); Console.WriteLine(e.Path);
        } else {
            if (!n.EndsWith(".yft") || !names.Contains(n[..^4])) continue;
            var yft = m.GetFile<YftFile>(e);
            var f = Path.Combine(outd, n + "__" + (++i) + ".xml");
            File.WriteAllText(f, YftXml.GetXml(yft, "")); Console.WriteLine(e.Path + " -> " + f);
        }
        } catch (Exception ex) { Console.WriteLine(e.Path + " ERROR " + ex.Message); }
    }
}
