// Dump vanilla GTA V vehicle models to CodeWalker XML, plus each model's dashboardType / diffuseTint from vehicles.meta.
// usage: dotnet run -- <outdir> <model> [<model> ...]      (GTA path from env GTA5_DIR)
using CodeWalker.GameFiles;
using System.Text.RegularExpressions;
var gta = Environment.GetEnvironmentVariable("GTA5_DIR") ?? throw new Exception("set GTA5_DIR to the GTA V install folder");
var outd = args[0];
var names = args.Skip(1).Select(a => a.ToLower()).ToHashSet();
GTA5Keys.LoadFromPath(gta, false, null);
var m = new RpfManager();
m.Init(gta, false, s => { }, s => Console.Error.WriteLine(s), false, true);
// shader names are hashes in the files: seed the ones vehicles use so the XML shows names
foreach (var s in new[] { "vehicle_dash_emissive", "vehicle_dash_emissive_opaque", "vehicle_paint1", "vehicle_paint2", "vehicle_paint3",
    "vehicle_paint4", "vehicle_vehglass", "vehicle_vehglass_inner", "vehicle_interior", "vehicle_interior2", "vehicle_mesh", "vehicle_shuts",
    "vehicle_lightsemissive", "vehicle_lights", "vehicle_emissive_opaque", "vehicle_emissive_alpha", "vehicle_generic", "vehicle_decal",
    "vehicle_decal2", "vehicle_badges", "vehicle_tire", "vehicle_licenseplate", "vehicle_detail", "vehicle_detail2" })
    JenkIndex.Ensure(s);
var metas = new List<string>();
foreach (var rpf in m.AllRpfs) {
    if (rpf.AllEntries == null) continue;
    foreach (var e in rpf.AllEntries) {
        var n = e.Name.ToLower();
        if (n == "vehicles.meta") {
            var t = System.Text.Encoding.UTF8.GetString(m.GetFileData(e.Path));
            foreach (Match mm in Regex.Matches(t, @"<modelName>(\w+)</modelName>[\s\S]*?<dashboardType>(\w+)</dashboardType>"))
                if (names.Contains(mm.Groups[1].Value.ToLower())) metas.Add(e.Path + " " + mm.Groups[1].Value + " " + mm.Groups[2].Value);
        }
        if (!n.EndsWith(".yft") || !names.Contains(n[..^4])) continue;
        try {
            File.WriteAllText(Path.Combine(outd, n + ".xml"), YftXml.GetXml(m.GetFile<YftFile>(e), ""));
            Console.WriteLine("wrote " + e.Path);
        } catch (Exception ex) { Console.WriteLine(e.Path + " ERROR " + ex.Message); }
    }
}
File.WriteAllLines(Path.Combine(outd, "dash_types.txt"), metas);
