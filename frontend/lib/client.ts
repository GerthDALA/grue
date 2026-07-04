"use client";

import { GrueApi, USE_FIXTURES } from "./api";
import { fixtureClient } from "./fixture-client";
import { httpClient } from "./http-client";

/** The API client every screen uses — live backend or fixtures, one flag. */
export const api: GrueApi = USE_FIXTURES ? fixtureClient : httpClient;
