from noise_ranker import media


def test_find_media_files_scans_folders_and_skips_hidden_and_other_files(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / ".cache").mkdir()
    for name in ["a.MP4", "sub/b.m4a", "notes.txt", "._a.mp4", ".cache/c.mp4", "clip.dat"]:
        (tmp_path / name).touch()
    explicit = tmp_path / "clip.dat"

    found = media.find_media_files([tmp_path, explicit, tmp_path])

    assert found == [tmp_path / "a.MP4", tmp_path / "sub" / "b.m4a", explicit]


def test_find_media_files_returns_nothing_for_a_folder_without_media(tmp_path):
    (tmp_path / "notes.txt").touch()
    assert media.find_media_files([tmp_path]) == []
