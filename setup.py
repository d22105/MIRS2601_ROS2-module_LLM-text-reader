from setuptools import find_packages, setup


package_name = "llm_text_reader"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", ["launch/tts.launch.py"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="MIRS2601",
    maintainer_email="maintainer@example.com",
    description="ROS 2 text-to-speech nodes for LLM output and UTF-8 text files.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "tts-node = llm_text_reader.tts_node:main",
            "txt-reader = llm_text_reader.txt_reader:main",
            "llm-ws-client = llm_text_reader.ws_llm_client:main",
        ],
    },
)
