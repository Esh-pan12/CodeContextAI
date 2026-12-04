from backend.processing.cleaner import (
    should_process_file,
    clean_content,
    clean_repository_files,
)


def test_file_filtering():
    assert should_process_file("src/main.py", 100)
    assert not should_process_file("node_modules/react/index.js", 100)
    assert not should_process_file("image.png", 100)
    assert not should_process_file("src/large.py", 600 * 1024)


def test_content_cleaning():
    sample = "print('Hello')   \r\n\r\n"
    cleaned = clean_content(sample)

    assert cleaned == "print('Hello')"


def test_repository_cleaning():
    files = [
        {
            "path": "src/main.py",
            "size": 20,
            "content": "print('Hello')   \n",
        },
        {
            "path": "image.png",
            "size": 100,
            "content": "binary",
        },
    ]

    result = clean_repository_files(files)

    assert len(result) == 1
    assert result[0]["content"] == "print('Hello')"