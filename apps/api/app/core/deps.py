from collections.abc import Iterator
from typing import Annotated, cast

from fastapi import Depends, Request
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.container import Container
from app.core.ports import Clock, EmailSender, JobQueue


def get_container(request: Request) -> Container:
    return cast(Container, request.app.state.container)


ContainerDep = Annotated[Container, Depends(get_container)]


def get_settings(container: ContainerDep) -> Settings:
    return container.settings


def get_clock(container: ContainerDep) -> Clock:
    return container.clock


def get_sender(container: ContainerDep) -> EmailSender:
    return container.sender


def get_jobs(container: ContainerDep) -> JobQueue:
    return container.jobs


def get_session_factory(container: ContainerDep) -> sessionmaker[Session]:
    return container.session_factory


SessionFactoryDep = Annotated[sessionmaker[Session], Depends(get_session_factory)]


def get_db(factory: SessionFactoryDep) -> Iterator[Session]:
    with factory() as db:
        yield db


SettingsDep = Annotated[Settings, Depends(get_settings)]
ClockDep = Annotated[Clock, Depends(get_clock)]
SenderDep = Annotated[EmailSender, Depends(get_sender)]
JobsDep = Annotated[JobQueue, Depends(get_jobs)]
DbDep = Annotated[Session, Depends(get_db)]
