# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from .string_case import to_camel_case, to_lower_camel_case, to_sentence_case, to_snake_case


def test_to_snake_case():
    assert to_snake_case("") == ""
    assert to_snake_case("hello") == "hello"
    assert to_snake_case("HelloWorld") == "hello_world"
    assert to_snake_case("helloWorld") == "hello_world"
    assert to_snake_case("Hello World") == "hello_world"
    assert to_snake_case("hello world") == "hello_world"
    assert to_snake_case("Hello-World") == "hello_world"
    assert to_snake_case("hello-world") == "hello_world"
    assert to_snake_case("HelloWorld123") == "hello_world123"
    assert to_snake_case("Hello123World") == "hello123_world"


def test_to_camel_case():
    assert to_camel_case("") == ""
    assert to_camel_case("hello") == "Hello"
    assert to_camel_case("hello_world") == "HelloWorld"
    assert to_camel_case("hello world") == "HelloWorld"
    assert to_camel_case("hello-world") == "HelloWorld"
    assert to_camel_case("hello123_world") == "Hello123World"
    assert to_camel_case("hello123 world") == "Hello123World"
    assert to_camel_case("hello123-world") == "Hello123World"
    assert to_camel_case("HELLO_WORLD") == "HelloWorld"
    assert to_camel_case("HELLO WORLD") == "HelloWorld"


def test_to_lower_camel_case():
    assert to_lower_camel_case("") == ""
    assert to_lower_camel_case("hello") == "hello"
    assert to_lower_camel_case("helloWorld") == "helloWorld"
    assert to_lower_camel_case("hello_world") == "helloWorld"
    assert to_lower_camel_case("hello-world") == "helloWorld"
    assert to_lower_camel_case("hello123World") == "hello123World"
    assert to_lower_camel_case("hello123_world") == "hello123World"
    assert to_lower_camel_case("hello123-world") == "hello123World"
    assert to_lower_camel_case("HELLO123_WORLD") == "hello123World"
    assert to_lower_camel_case("HELLO123 WORLD") == "hello123World"


def test_to_sentence_case():
    assert to_sentence_case("") == ""
    assert to_sentence_case("hello") == "Hello"
    assert to_sentence_case("HelloWorld") == "Hello world"
    assert to_sentence_case("helloWorld") == "Hello world"
    assert to_sentence_case("Hello World") == "Hello world"
    assert to_sentence_case("hello world") == "Hello world"
    assert to_sentence_case("Hello-World") == "Hello world"
    assert to_sentence_case("hello-world") == "Hello world"
    assert to_sentence_case("HelloWorld123") == "Hello world123"
    assert to_sentence_case("Hello123World") == "Hello123 world"
