using Sprint;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Capturas automáticas sin ventana. SPRINT_SHOTS="menu;race;settings;results;circuito:14;neon:20:2" (pista:segundos:cámara), SPRINT_OUT=carpeta.
[InitializeOnLoad]
public static class Shots
{
    static Shots() { EditorApplication.playModeStateChanged += s => { if (s == PlayModeStateChange.EnteredPlayMode && SessionState.GetBool("shots", false)) new GameObject("Shots").AddComponent<ShotRunner>(); }; }
    public static void Run() { SessionState.SetBool("shots", true); PlayerPrefs.DeleteKey("sprint.cfg"); Content.Discard(); if (System.IO.Directory.Exists(Content.Root)) System.IO.Directory.Delete(Content.Root, true); EditorSceneManager.OpenScene("Assets/Main.unity"); EditorApplication.EnterPlaymode(); }
}
