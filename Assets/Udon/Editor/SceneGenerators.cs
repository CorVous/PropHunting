using UnityEditor;
using UnityEngine;

// Main.unity is the world (Cor, 2026-12-03): it is edited in place and saved through the editor. Nothing rebuilds it
// on save, build, export or upload. The generators it was first made with are kept here, behind a question, for the
// rare case a whole part is wanted fresh from code: each one deletes its part of the scene and makes it again, so
// whatever was changed there by hand is lost.
// (The per-round maps are still generated at runtime by MapGenUdon: that is gameplay, not the scene.)
public static class SceneGenerators
{
    const string Root = "PropHunt/Rebuild (replaces hand edits)/";

    static bool Ask(string what)
    {
        if (Application.isBatchMode) return true;
        return EditorUtility.DisplayDialog("PropHunt: rebuild " + what + "?",
            "The world scene is edited in place. This deletes " + what + " in the open scene and makes it again from code, "
            + "so any change made to it by hand is lost.\n\nUsually you want to edit the scene directly instead.",
            "Rebuild it", "Cancel");
    }

    [MenuItem(Root + "Whole world scene")]
    static void World() { if (Ask("the whole World object (lobby, game, boards)")) WorldSceneBuilder.Build(); }

    [MenuItem(Root + "Credits board")]
    static void Credits() { if (Ask("the credits board")) WorldSceneBuilder.RebuildCredits(); }

    [MenuItem(Root + "Match screen")]
    static void Match() { if (Ask("the match screen")) LobbyBuilder.RebuildVeil(); }

    [MenuItem(Root + "Audio board")]
    static void Audio() { if (Ask("the audio board")) AudioBoardMenu.Rebuild(); }

    [MenuItem(Root + "Language board")]
    static void Lang() { if (Ask("the language board")) LangBoardMenu.Rebuild(); }

    [MenuItem(Root + "Weapons")]
    static void Weapons() { if (Ask("the weapons")) WeaponBuilder.Menu(); }
}
