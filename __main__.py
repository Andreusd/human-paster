try:
    from human_paster.app import main
except ModuleNotFoundError:
    from app import main

if __name__ == "__main__":
    main()
