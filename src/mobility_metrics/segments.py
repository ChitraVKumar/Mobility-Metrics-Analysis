"""Group stations by the role they play in the network."""

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from . import config

FEATURES = ["weekend_share", "casual_share", "am_departure_share", "am_balance", "pm_balance"]


def cluster(profile: pd.DataFrame, k: int) -> pd.Series:
    scaled = StandardScaler().fit_transform(profile[FEATURES])
    labels = KMeans(n_clusters=k, n_init=50, random_state=config.SEED).fit_predict(scaled)
    return pd.Series(labels, index=profile.index)


def silhouettes(profile: pd.DataFrame, options: range = range(2, 8)) -> pd.Series:
    scaled = StandardScaler().fit_transform(profile[FEATURES])
    return pd.Series({k: silhouette_score(scaled, cluster(profile, k)) for k in options}, name="silhouette")


def stability(this_year: pd.DataFrame, last_year: pd.DataFrame, k: int) -> float:
    """Do the same stations group together when the year before is clustered instead?

    Adjusted Rand index: 1 is identical grouping, 0 is no better than chance.
    """
    a = pd.Series(cluster(this_year, k).to_numpy(), index=this_year["station_id"])
    b = pd.Series(cluster(last_year, k).to_numpy(), index=last_year["station_id"])
    shared = a.index.intersection(b.index)
    return adjusted_rand_score(a[shared], b[shared])


def name_roles(profile: pd.DataFrame, labels: pd.Series) -> pd.Series:
    """Name the two groups by which way bikes flow there in the morning."""
    balance = profile.groupby(labels)["am_balance"].mean()
    names = {balance.idxmax(): "Morning origin", balance.idxmin(): "Morning destination"}
    return labels.map(names)
