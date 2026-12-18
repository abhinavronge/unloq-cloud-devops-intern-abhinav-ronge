import uvicorn

from . import config


def main() -> None:
    uvicorn.run("shelf.main:app", host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    main()
